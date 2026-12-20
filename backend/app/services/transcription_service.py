"""Local transcription of bundled samples and uploaded synthetic audio."""

import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_engine.speech.audio_decoding import (
    TARGET_SAMPLE_RATE,
    AudioValidationError,
    decode_audio,
)
from ai_engine.speech.audio_features import measure_signal
from ai_engine.speech.speech_to_text import (
    MODEL_SIZE,
    SYNTHETIC_AUDIO_DIR,
    transcribe_samples,
)
from ai_engine.speech.transcript_quality import (
    assess_transcript,
    is_uncertain_segment,
)
from backend.app.models import AudioRun, Transcription, User
from backend.app.models.case import utc_now
from backend.app.schemas.workspace import (
    TranscriptionRecord,
    TranscriptionResult,
    contains_contact_details,
)
from backend.app.security.permissions import ADMINISTRATOR
from backend.app.services.audit_service import record_event


class TranscriptionNotFoundError(LookupError):
    """No saved transcription has the requested ID."""


class TranscriptionUnavailableError(RuntimeError):
    """The speech model could not be loaded or run."""


def transcribe(
    session: Session,
    user: User,
    *,
    upload: bytes | None,
    sample_id: str | None,
    language: str | None,
    save: bool,
) -> TranscriptionResult:
    """Transcribe in memory; the recording itself is never saved."""
    source = "upload" if sample_id is None else "sample"
    data = (
        upload
        if sample_id is None
        else (SYNTHETIC_AUDIO_DIR / sample_id).read_bytes()
    )
    run = AudioRun(
        user_id=user.id, source=source, language=language, model_size=MODEL_SIZE
    )
    session.add(run)
    started = time.monotonic()
    try:
        samples = decode_audio(data or b"")
        run.duration_seconds = round(samples.size / TARGET_SAMPLE_RATE, 2)
        result = transcribe_samples(samples, language=language)
    except AudioValidationError:
        run.status = "rejected"
        session.commit()
        raise
    except (OSError, RuntimeError, ValueError) as error:
        run.status = "failed"
        session.commit()
        raise TranscriptionUnavailableError from error
    quality = assess_transcript(result, samples, TARGET_SAMPLE_RATE, language)
    run.status = result["status"]
    run.language = result["language"]
    run.processing_seconds = round(time.monotonic() - started, 2)
    run.quality = quality["level"]

    saved_id = None
    save_message = None
    if save and not result["text"]:
        save_message = "Nothing was saved because no speech was detected."
    elif save and contains_contact_details(result["text"]):
        save_message = (
            "Nothing was saved because the transcript seems to contain "
            "contact details."
        )
    elif save:
        record = Transcription(
            source=source,
            language=result["language"],
            model_size=result["model_size"],
            machine_text=result["text"],
            created_by_id=user.id,
        )
        session.add(record)
        record_event(session, "transcription_saved", source)
        session.flush()
        saved_id = record.id
    session.commit()

    return TranscriptionResult(
        source=source,
        status=result["status"],
        text=result["text"],
        language=result["language"],
        language_probability=result["language_probability"],
        segments=[
            {**segment, "uncertain": is_uncertain_segment(segment)}
            for segment in result["segments"]
        ],
        model_size=result["model_size"],
        notice=result["notice"],
        quality=quality,
        audio_features=measure_signal(samples, TARGET_SAMPLE_RATE, result["text"]),
        saved_id=saved_id,
        save_message=save_message,
    )


def require_own_transcription(
    session: Session, transcription_id: int, user: User
) -> None:
    """Only administrators may open a transcript that someone else saved."""
    owner = session.execute(
        select(Transcription.created_by_id).where(Transcription.id == transcription_id)
    ).first()
    if owner is None or (user.role != ADMINISTRATOR and owner[0] != user.id):
        raise TranscriptionNotFoundError(transcription_id)


def list_transcriptions(session: Session, user: User) -> list[TranscriptionRecord]:
    query = select(Transcription).order_by(Transcription.id.desc()).limit(50)
    if user.role != ADMINISTRATOR:
        query = query.where(Transcription.created_by_id == user.id)
    rows = session.scalars(query)
    return [TranscriptionRecord.model_validate(row) for row in rows]


def correct_transcription(
    session: Session, transcription_id: int, corrected_text: str, user: User
) -> TranscriptionRecord:
    require_own_transcription(session, transcription_id, user)
    record = session.get_one(Transcription, transcription_id)
    record.corrected_text = corrected_text
    record.corrected_at = utc_now()
    record_event(session, "transcription_corrected", f"transcription {record.id}")
    session.commit()
    return TranscriptionRecord.model_validate(record)
