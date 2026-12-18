"""Synthetic sample assessments and transient wellbeing questionnaire routes."""

import logging
from typing import Literal

from fastapi import APIRouter, HTTPException, status

from ai_engine.speech.speech_to_text import (
    SYNTHETIC_AUDIO_DIR,
    TranscriptionResult,
    transcribe_audio,
)
from backend.app.schemas.assessment import AssessmentResponse, SyntheticCaseOption
from backend.app.schemas.questionnaire import (
    QuestionnaireAssessmentResponse,
    QuestionnaireFollowUpsResponse,
    QuestionnaireResponse,
    QuestionnaireSubmission,
    SyntheticTranscriptionRequest,
    TranscriptionResponse,
)
from backend.app.services.assessment_service import (
    SyntheticCaseNotFoundError,
    assess_synthetic_case,
    list_synthetic_cases,
)
from backend.app.services.questionnaire_service import (
    assess_questionnaire,
    get_questionnaire,
    get_questionnaire_follow_ups,
)


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/assessments", tags=["assessments"])


@router.get("/synthetic-cases", response_model=list[SyntheticCaseOption])
def get_synthetic_case_options() -> list[SyntheticCaseOption]:
    return list_synthetic_cases()


@router.get(
    "/questionnaire",
    response_model=QuestionnaireResponse,
)
def get_wellbeing_questionnaire(
    language: Literal["en", "hi"] = "en",
) -> QuestionnaireResponse:
    notice = (
        "For synthetic demonstrations only. Answers are processed locally for "
        "this response and are not stored. This is not a diagnosis or safety assessment."
        if language == "en"
        else "केवल कृत्रिम उदाहरणों के प्रदर्शन के लिए। उत्तर स्थानीय रूप से "
        "संसाधित होते हैं और सहेजे नहीं जाते। यह निदान या सुरक्षा आकलन नहीं है।"
    )
    return QuestionnaireResponse(
        questionnaire_id="wellbeing_check_in",
        language=language,
        questions=get_questionnaire(language),
        data_handling="not_stored",
        notice=notice,
    )


@router.get(
    "/{case_id}",
    response_model=AssessmentResponse,
    responses={404: {"description": "Synthetic case was not found"}},
)
def get_synthetic_assessment(case_id: str) -> AssessmentResponse:
    try:
        return assess_synthetic_case(case_id)
    except SyntheticCaseNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Synthetic case not found",
        ) from error


@router.post(
    "/questionnaire/follow-ups",
    response_model=QuestionnaireFollowUpsResponse,
)
def get_wellbeing_follow_ups(
    submission: QuestionnaireSubmission,
) -> QuestionnaireFollowUpsResponse:
    try:
        questions = get_questionnaire_follow_ups(submission)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
    return QuestionnaireFollowUpsResponse(
        language=submission.language,
        follow_up_questions=questions,
        notice=(
            "For synthetic demonstrations only. These optional, non-leading "
            "prompts are based only on your selected answers."
            if submission.language == "en"
            else "केवल कृत्रिम उदाहरणों के लिए। ये वैकल्पिक, खुले प्रश्न आपके "
            "चुने हुए उत्तरों पर आधारित हैं।"
        ),
    )


@router.post(
    "/questionnaire/assess",
    response_model=QuestionnaireAssessmentResponse,
)
def submit_wellbeing_questionnaire(
    submission: QuestionnaireSubmission,
) -> QuestionnaireAssessmentResponse:
    try:
        return assess_questionnaire(submission)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.post(
    "/transcriptions/synthetic",
    response_model=TranscriptionResponse,
    responses={
        422: {"description": "Only bundled synthetic audio is supported"},
        503: {"description": "Local transcription is unavailable"},
    },
)
def transcribe_synthetic_sample(
    request: SyntheticTranscriptionRequest,
) -> TranscriptionResult:
    """Transcribe one bundled recording locally; never accepts arbitrary uploads."""
    try:
        return transcribe_audio(
            SYNTHETIC_AUDIO_DIR / request.audio_id,
            language=request.language,
        )
    except (OSError, RuntimeError, ValueError) as error:
        # Missing audio, failed model download/load, or undecodable audio.
        logger.exception("Synthetic transcription failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Transcription failed and no transcript was produced. "
                "The first run needs internet access to download the "
                "local speech model."
            ),
        ) from error
