"""Validated API contracts for transient, non-diagnostic self-checks."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from ai_engine.assessment.questionnaire import AssessmentQuestion
from ai_engine.nlp.emotion_analysis import EmotionCue


class QuestionnaireSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    consent_to_process: Literal[True]
    language: Literal["en", "hi"] = "en"
    responses: dict[str, StrictInt] = Field(default_factory=dict, max_length=4)
    follow_up_answers: dict[
        str, Annotated[str, Field(max_length=32)]
    ] = Field(default_factory=dict, max_length=3)
    reflection: str | None = Field(default=None, max_length=500)


class QuestionnaireResponse(BaseModel):
    questionnaire_id: Literal["wellbeing_check_in"]
    language: Literal["en", "hi"]
    questions: list[AssessmentQuestion]
    data_handling: Literal["not_stored"]
    notice: str


class QuestionnaireFollowUpsResponse(BaseModel):
    language: Literal["en", "hi"]
    follow_up_questions: list[AssessmentQuestion]
    notice: str


class SelfReportedObservation(BaseModel):
    question_id: str
    response_value: int
    explanation: str


class EmotionAnalysisResponse(BaseModel):
    method: Literal["bilingual_keyword_heuristic"]
    cues: list[EmotionCue]
    limitations: str


class QuestionnaireAssessmentResponse(BaseModel):
    assessment_type: Literal["non_diagnostic_wellbeing_check_in"]
    language: Literal["en", "hi"]
    answered_questions: int
    total_questions: int
    response_completeness_percent: int = Field(ge=0, le=100)
    completeness_notice: str
    observations: list[SelfReportedObservation]
    emotional_language: EmotionAnalysisResponse
    follow_up_questions: list[AssessmentQuestion]
    data_handling: Literal["not_stored"]
    limitations: list[str]


class SyntheticTranscriptionRequest(BaseModel):
    audio_id: Literal[
        "synthetic_whisper_smoke_test.wav",
        "synthetic_hindi_whisper_smoke_test.wav",
    ]
    language: Literal["en", "hi"] | None = None


class TranscriptSegmentResponse(BaseModel):
    start: float
    end: float
    text: str


class TranscriptionResponse(BaseModel):
    status: Literal["completed", "no_speech_detected"]
    text: str
    language: str
    language_probability: float = Field(ge=0, le=1)
    segments: list[TranscriptSegmentResponse]
    model_size: str
    data_label: Literal["synthetic"]
    human_review_required: Literal[True]
    operator_correction_required: Literal[True]
    notice: str
