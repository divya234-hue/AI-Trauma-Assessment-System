"""Cases, human review, analysis, transcription and analytics routes."""

import logging
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from ai_engine.assessment.explanation import (
    ENGINE_NAME,
    ENGINE_VERSION,
    TextAnalysis,
)
from ai_engine.speech.audio_decoding import (
    MAX_DURATION_SECONDS,
    MAX_UPLOAD_BYTES,
    AudioValidationError,
)
from ai_engine.speech.speech_to_text import (
    MODEL_DOWNLOAD_MB,
    MODEL_SIZE,
    is_model_downloaded,
    speech_device,
)
from backend.app.config import APP_VERSION, RETENTION_DAYS
from backend.app.schemas.workspace import (
    INDICATOR_NAMES,
    AnalyticsResponse,
    CaseCreate,
    CaseDeletionResult,
    CaseDetail,
    CaseLanguage,
    CasePage,
    CorrectionUpdate,
    DashboardResponse,
    NoteCreate,
    ReviewStatus,
    ReviewUpdate,
    SystemResponse,
    TextAnalysisRequest,
    TranscriptionCorrection,
    TranscriptionDeletionResult,
    TranscriptionRecord,
    TranscriptionResult,
)
from backend.app.security.permissions import (
    CurrentUser,
    Database,
    ReviewingUser,
    SubmittingUser,
    check_case_visible,
)
from backend.app.services import (
    analytics_service,
    case_service,
    deletion_service,
    transcription_service,
)


logger = logging.getLogger(__name__)

router = APIRouter()
# Runs before any route that names one case.
visible_case = [Depends(check_case_visible)]


def _check_dates(date_from: date | None, date_to: date | None) -> None:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "The start date must not be after the end date")


@router.get("/system", response_model=SystemResponse, tags=["system"])
def get_system(session: Database) -> SystemResponse:
    try:
        session.execute(text("SELECT 1 FROM cases LIMIT 1"))
        database = "ok"
    except SQLAlchemyError:
        logger.exception("Database health check failed")
        database = "unavailable"
    return SystemResponse(
        app_version=APP_VERSION,
        data_mode="synthetic_only",
        assessment_mode="non_diagnostic",
        database=database,
        engine_name=ENGINE_NAME,
        engine_version=ENGINE_VERSION,
        indicator_names=INDICATOR_NAMES,
        speech_model=f"faster-whisper {MODEL_SIZE}",
        speech_model_downloaded=is_model_downloaded(),
        speech_model_download_mb=MODEL_DOWNLOAD_MB[MODEL_SIZE],
        speech_device=speech_device(),
        max_upload_mb=MAX_UPLOAD_BYTES // (1024 * 1024),
        max_audio_seconds=MAX_DURATION_SECONDS,
        languages=["English", "Hindi", "Hinglish"],
        authentication="local_accounts",
        encryption="AES-256-GCM",
        retention_days=RETENTION_DAYS or None,
    )


@router.get("/dashboard", response_model=DashboardResponse, tags=["analytics"])
def get_dashboard(session: Database, user: CurrentUser) -> DashboardResponse:
    return analytics_service.get_dashboard(session, user)


@router.get("/analytics", response_model=AnalyticsResponse, tags=["analytics"])
def get_analytics(
    session: Database,
    user: CurrentUser,
    date_from: date | None = None,
    date_to: date | None = None,
) -> AnalyticsResponse:
    _check_dates(date_from, date_to)
    return analytics_service.get_analytics(session, user, date_from, date_to)


@router.post("/analysis/text", response_model=TextAnalysis, tags=["analysis"])
def analyze_text(payload: TextAnalysisRequest) -> TextAnalysis:
    """Analyze fictional text for this response only; nothing is stored."""
    return case_service.analyze_submission(payload)


@router.get("/cases", response_model=CasePage, tags=["cases"])
def list_cases(
    session: Database,
    user: CurrentUser,
    search: Annotated[str, Query(max_length=32)] = "",
    language: CaseLanguage | None = None,
    status: ReviewStatus | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    sort: case_service.SortField = "case_id",
    order: Literal["asc", "desc"] = "asc",
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
    read_now_first: bool = False,
) -> CasePage:
    _check_dates(date_from, date_to)
    return case_service.list_cases(
        session,
        user,
        search=search.strip(),
        language=language,
        status=status,
        date_from=date_from,
        date_to=date_to,
        sort=sort,
        descending=order == "desc",
        page=page,
        page_size=page_size,
        read_now_first=read_now_first,
    )


@router.post("/cases", response_model=CaseDetail, status_code=201, tags=["cases"])
def create_case(
    payload: CaseCreate, session: Database, user: SubmittingUser
) -> CaseDetail:
    return case_service.create_case(session, payload, user)


@router.get(
    "/cases/{case_id}",
    response_model=CaseDetail,
    dependencies=visible_case,
    tags=["cases"],
)
def get_case(case_id: str, session: Database, user: CurrentUser) -> CaseDetail:
    return case_service.get_case_detail(session, case_id, user)


@router.delete(
    "/cases/{case_id}",
    response_model=CaseDeletionResult,
    responses={
        403: {"description": "Not allowed for this account"},
        404: {"description": "Case not found"},
    },
    dependencies=visible_case,
    tags=["cases"],
)
def delete_case(
    case_id: str, session: Database, user: CurrentUser
) -> CaseDeletionResult:
    """Permanently delete a case with its analyses, review, notes and history.

    Administrators may delete any case, operators only their own unreviewed ones.
    """
    try:
        return deletion_service.delete_case(session, case_id, user)
    except deletion_service.DeletionNotAllowedError as error:
        raise HTTPException(
            403, "Only an administrator can delete this case."
        ) from error


@router.post(
    "/cases/{case_id}/assessments",
    response_model=CaseDetail,
    status_code=201,
    dependencies=visible_case,
    tags=["cases"],
)
def assess_case(case_id: str, session: Database, user: CurrentUser) -> CaseDetail:
    return case_service.assess_case(session, case_id, user)


@router.patch(
    "/cases/{case_id}/review",
    response_model=CaseDetail,
    dependencies=visible_case,
    tags=["review"],
)
def update_review(
    case_id: str, payload: ReviewUpdate, session: Database, user: ReviewingUser
) -> CaseDetail:
    return case_service.update_review(session, case_id, payload, user)


@router.post(
    "/cases/{case_id}/review/notes",
    response_model=CaseDetail,
    status_code=201,
    dependencies=visible_case,
    tags=["review"],
)
def add_note(
    case_id: str, payload: NoteCreate, session: Database, user: ReviewingUser
) -> CaseDetail:
    return case_service.add_note(session, case_id, payload.text, user)


@router.put(
    "/cases/{case_id}/review/corrections/{indicator}",
    response_model=CaseDetail,
    dependencies=visible_case,
    tags=["review"],
)
def correct_indicator(
    case_id: str,
    indicator: str,
    payload: CorrectionUpdate,
    session: Database,
    user: ReviewingUser,
) -> CaseDetail:
    if indicator not in INDICATOR_NAMES:
        raise HTTPException(422, "Unknown indicator")
    return case_service.correct_indicator(session, case_id, indicator, payload, user)


@router.post(
    "/transcriptions", response_model=TranscriptionResult, tags=["transcription"]
)
def transcribe(
    session: Database,
    user: SubmittingUser,
    confirm_synthetic: Annotated[Literal["true"], Form()],
    file: Annotated[UploadFile | None, File()] = None,
    sample_id: Annotated[
        Literal[
            "synthetic_whisper_smoke_test.wav",
            "synthetic_hindi_whisper_smoke_test.wav",
        ]
        | None,
        Form(),
    ] = None,
    language: Annotated[Literal["en", "hi", "hinglish"] | None, Form()] = None,
    save: Annotated[bool, Form()] = False,
) -> TranscriptionResult:
    """Transcribe one synthetic upload or bundled sample on this machine."""
    if (file is None) == (sample_id is None):
        raise HTTPException(422, "Send either an audio file or a sample_id")
    upload = file.file.read(MAX_UPLOAD_BYTES + 1) if file else None
    if upload is not None and len(upload) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "The audio file is larger than 10 MB.")
    try:
        return transcription_service.transcribe(
            session,
            user,
            upload=upload,
            sample_id=sample_id,
            language=language,
            save=save,
        )
    except AudioValidationError as error:
        raise HTTPException(422, str(error)) from error
    except transcription_service.TranscriptionUnavailableError as error:
        logger.exception("Transcription failed")
        raise HTTPException(
            503,
            "Transcription failed and no transcript was produced. "
            + (
                "The computer may be short of memory; close other programs "
                "or choose a smaller SAHAARA_SPEECH_MODEL."
                if is_model_downloaded()
                else "The speech model is not downloaded yet, which needs "
                "internet access and free disk space."
            ),
        ) from error


@router.get(
    "/transcriptions",
    response_model=list[TranscriptionRecord],
    tags=["transcription"],
)
def list_transcriptions(
    session: Database, user: SubmittingUser
) -> list[TranscriptionRecord]:
    return transcription_service.list_transcriptions(session, user)


@router.patch(
    "/transcriptions/{transcription_id}",
    response_model=TranscriptionRecord,
    tags=["transcription"],
)
def correct_transcription(
    transcription_id: int,
    payload: TranscriptionCorrection,
    session: Database,
    user: SubmittingUser,
) -> TranscriptionRecord:
    try:
        return transcription_service.correct_transcription(
            session, transcription_id, payload.corrected_text, user
        )
    except transcription_service.TranscriptionNotFoundError as error:
        raise HTTPException(404, "Saved transcription not found") from error


@router.delete(
    "/transcriptions/{transcription_id}",
    response_model=TranscriptionDeletionResult,
    responses={404: {"description": "Saved transcription not found"}},
    tags=["transcription"],
)
def delete_transcription(
    transcription_id: int, session: Database, user: SubmittingUser
) -> TranscriptionDeletionResult:
    """Permanently delete a saved transcript and its correction."""
    try:
        return deletion_service.delete_transcription(session, transcription_id, user)
    except transcription_service.TranscriptionNotFoundError as error:
        raise HTTPException(404, "Saved transcription not found") from error
