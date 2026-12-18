"""API contracts for cases, reviews, analysis, transcription and analytics."""

import re
from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from ai_engine.assessment.explanation import TextAnalysis
from ai_engine.nlp.indicator_detection import INDICATOR_PATTERNS
from ai_engine.nlp.text_preprocessing import tokenize_text
from ai_engine.speech.audio_features import AudioFeatureResult
from backend.app.schemas.questionnaire import TranscriptSegmentResponse


INDICATOR_NAMES = sorted(INDICATOR_PATTERNS)

CaseLanguage = Literal["English", "Hindi", "Hinglish"]
ReviewStatus = Literal["pending", "in_review", "further_review", "reviewed"]
SupportPathway = Literal[
    "counselling", "legal", "medical", "police", "witness_protection", "emergency"
]

_EMAIL = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
_LONG_NUMBER = re.compile(r"(?:\d[\s\-()]*){10,}")


def contains_contact_details(text: str) -> bool:
    """Spot e-mail addresses and phone- or ID-length numbers."""
    return bool(_EMAIL.search(text) or _LONG_NUMBER.search(text))


def _reject_contact_details(text: str) -> str:
    if contains_contact_details(text):
        raise ValueError(
            "Remove e-mail addresses and long numbers; only fictional content "
            "without contact details can be saved"
        )
    return text


def _require_a_word(text: str) -> str:
    if not tokenize_text(text):
        raise ValueError("Enter at least one word")
    return text


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


UtcDatetime = Annotated[datetime, AfterValidator(_as_utc)]
AnalysisText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=5000),
    AfterValidator(_require_a_word),
]
StoredText = Annotated[AnalysisText, AfterValidator(_reject_contact_details)]
ShortStoredText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=2000),
    AfterValidator(_reject_contact_details),
]


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _Row(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# Requests


class TextAnalysisRequest(_Request):
    confirm_synthetic: Literal[True]
    text: AnalysisText
    language: Literal["auto", "English", "Hindi", "Hinglish"] = "auto"


class CaseCreate(_Request):
    confirm_synthetic: Literal[True]
    language: CaseLanguage
    text: StoredText


class ReviewUpdate(_Request):
    status: ReviewStatus | None = None
    conclusion: ShortStoredText | None = None
    support_pathways: list[SupportPathway] | None = Field(default=None, max_length=6)


class NoteCreate(_Request):
    text: Annotated[ShortStoredText, Field(min_length=1)]


class CorrectionUpdate(_Request):
    decision: Literal["confirmed", "rejected", "added"]
    reason: ShortStoredText = ""


class TranscriptionCorrection(_Request):
    corrected_text: StoredText


# Responses


class CaseListItem(BaseModel):
    case_id: str
    language: str
    source: Literal["bundled", "user_created"]
    data_label: Literal["synthetic"]
    created_at: UtcDatetime
    review_status: ReviewStatus
    analyzed: bool


class CasePage(BaseModel):
    items: list[CaseListItem]
    total: int
    page: int
    page_size: int


class AssessmentRecord(_Row):
    id: int
    created_at: UtcDatetime
    result: TextAnalysis


class NoteRecord(_Row):
    id: int
    text: str
    created_at: UtcDatetime


class CorrectionRecord(_Row):
    indicator: str
    decision: Literal["confirmed", "rejected", "added"]
    reason: str
    updated_at: UtcDatetime


class ReviewRecord(_Row):
    status: ReviewStatus
    conclusion: str
    support_pathways: list[SupportPathway]
    updated_at: UtcDatetime
    completed_at: UtcDatetime | None
    notes: list[NoteRecord]
    corrections: list[CorrectionRecord]


class ActivityItem(BaseModel):
    id: int
    case_id: str | None
    action: str
    detail: str
    created_at: UtcDatetime


class CaseDetail(CaseListItem):
    text: str
    latest_assessment: AssessmentRecord | None
    assessment_count: int
    review: ReviewRecord
    allowed_statuses: list[ReviewStatus]
    history: list[ActivityItem]


class TranscriptionResult(BaseModel):
    source: Literal["sample", "upload"]
    status: Literal["completed", "no_speech_detected"]
    text: str
    language: str
    language_probability: float
    segments: list[TranscriptSegmentResponse]
    model_size: str
    notice: str
    audio_features: AudioFeatureResult
    saved_id: int | None
    save_message: str | None


class TranscriptionRecord(_Row):
    id: int
    source: str
    language: str
    model_size: str
    machine_text: str
    corrected_text: str | None
    created_at: UtcDatetime
    corrected_at: UtcDatetime | None


class CaseDeletionResult(BaseModel):
    case_id: str
    removed: dict[str, int]


class TranscriptionDeletionResult(BaseModel):
    id: int


class CountItem(BaseModel):
    label: str
    count: int


class DayCount(BaseModel):
    day: str
    count: int


class AnalyticsResponse(BaseModel):
    data_label: Literal["synthetic"]
    total_cases: int
    analyzed_cases: int
    reviewed_cases: int
    completion_percent: int | None
    cases_by_language: list[CountItem]
    cases_by_status: list[CountItem]
    cases_by_source: list[CountItem]
    indicators: list[CountItem]
    analyses_per_day: list[DayCount]
    reviews_completed_per_day: list[DayCount]


class DashboardResponse(BaseModel):
    total_cases: int
    awaiting_review: int
    reviewed: int
    analyzed: int
    cases_by_language: list[CountItem]
    recent_cases: list[CaseListItem]
    recent_activity: list[ActivityItem]


class SystemResponse(BaseModel):
    app_version: str
    data_mode: Literal["synthetic_only"]
    assessment_mode: Literal["non_diagnostic"]
    database: Literal["ok", "unavailable"]
    engine_name: str
    engine_version: str
    indicator_names: list[str]
    speech_model: str
    speech_model_downloaded: bool
    speech_model_download_mb: int
    speech_device: Literal["CPU", "GPU"]
    max_upload_mb: int
    max_audio_seconds: int
    languages: list[str]
    authentication: Literal["not_implemented"]
    encryption: Literal["AES-256-GCM"]
    retention_days: int | None
