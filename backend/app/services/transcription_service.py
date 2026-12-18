"""Local transcription of bundled samples and uploaded synthetic audio."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_engine.speech.audio_decoding import TARGET_SAMPLE_RATE, decode_audio
from ai_engine.speech.audio_features import measure_signal
from ai_engine.speech.speech_to_text import (
    SYNTHETIC_AUDIO_DIR,
    transcribe_samples,
)
from backend.app.models import Transcription
from backend.app.models.case import utc_now
from backend.app.schemas.workspace import (
    TranscriptionRecord,
    TranscriptionResult,
    contains_contact_details,
)
from backend.app.services.case_service import record_event


class TranscriptionNotFoundError(LookupError):
    """No saved transcription has the requested ID."""


class TranscriptionUnavailableError(RuntimeError):
    """The speech model could not be loaded or run."""


def transcribe(
    session: Session,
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
    samples = decode_audio(data or b"")
    try:
        result = transcribe_samples(samples, language=language)
    except (OSError, RuntimeError, ValueError) as error:
        raise TranscriptionUnavailableError from error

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
        )
        session.add(record)
        record_event(session, "transcription_saved", source)
        session.commit()
        saved_id = record.id

    return TranscriptionResult(
        source=source,
        status=result["status"],
        text=result["text"],
        language=result["language"],
        language_probability=result["language_probability"],
        segments=result["segments"],
        model_size=result["model_size"],
        notice=result["notice"],
        audio_features=measure_signal(samples, TARGET_SAMPLE_RATE, result["text"]),
        saved_id=saved_id,
        save_message=save_message,
    )


def list_transcriptions(session: Session) -> list[TranscriptionRecord]:
    rows = session.scalars(
        select(Transcription).order_by(Transcription.id.desc()).limit(50)
    )
    return [TranscriptionRecord.model_validate(row) for row in rows]


def correct_transcription(
    session: Session, transcription_id: int, corrected_text: str
) -> TranscriptionRecord:
    record = session.get(Transcription, transcription_id)
    if record is None:
        raise TranscriptionNotFoundError(transcription_id)
    record.corrected_text = corrected_text
    record.corrected_at = utc_now()
    record_event(session, "transcription_corrected", f"transcription {record.id}")
    session.commit()
    return TranscriptionRecord.model_validate(record)
