"""Transient orchestration for the bilingual wellbeing questionnaire."""

from ai_engine.assessment.questionnaire import (
    AssessmentQuestion,
    Language,
    get_core_questions,
    get_follow_up_answer_options,
    get_follow_up_questions,
)
from ai_engine.nlp.emotion_analysis import analyze_emotion_cues
from backend.app.schemas.questionnaire import (
    QuestionnaireAssessmentResponse,
    QuestionnaireSubmission,
    SelfReportedObservation,
)


_OBSERVATION_COPY = {
    "en": {
        "distress_today": (
            "You reported that managing your feelings today felt difficult."
        ),
        "daily_impact": (
            "You reported that stress or feelings affected your usual routine."
        ),
        "support_access": (
            "You reported that reaching support feels difficult right now."
        ),
        "coping_confidence": (
            "You reported limited confidence in finding something helpful right now."
        ),
    },
    "hi": {
        "distress_today": (
            "आपने बताया कि आज अपनी भावनाओं को संभालना कठिन लगा।"
        ),
        "daily_impact": (
            "आपने बताया कि तनाव या भावनाओं का सामान्य दिनचर्या पर असर पड़ा।"
        ),
        "support_access": (
            "आपने बताया कि अभी सहायता तक पहुँचना कठिन लग रहा है।"
        ),
        "coping_confidence": (
            "आपने बताया कि अभी मददगार चीज़ ढूँढ पाने का भरोसा कम है।"
        ),
    },
}

_LIMITATIONS = {
    "en": [
        "For synthetic demonstrations only; do not enter real personal or trauma information.",
        "This self-check is not a diagnosis, clinical scale, or safety assessment.",
        "Answers and reflection text are processed for this response only and are not saved.",
        "If you need help now, contact a trusted person or qualified local support; do not wait for an AI result.",
    ],
    "hi": [
        "केवल काल्पनिक उदाहरणों के लिए; अपनी वास्तविक निजी या आघात संबंधी जानकारी न दें।",
        "यह स्व-जाँच निदान, चिकित्सीय पैमाना या सुरक्षा आकलन नहीं है।",
        "आपके जवाब और लिखी बात केवल यह परिणाम दिखाने के लिए इस्तेमाल होते हैं; सहेजे नहीं जाते।",
        "अगर अभी मदद चाहिए, तो किसी भरोसेमंद व्यक्ति या अपने इलाके की योग्य सहायता सेवा से संपर्क करें; AI के परिणाम का इंतज़ार न करें।",
    ],
}


def _validate_submission(submission: QuestionnaireSubmission) -> None:
    allowed_question_ids = {
        question["id"] for question in get_core_questions(submission.language)
    }
    unknown_questions = set(submission.responses) - allowed_question_ids
    if unknown_questions:
        raise ValueError(
            "Unknown questionnaire response IDs: "
            + ", ".join(sorted(unknown_questions))
        )
    if any(not 0 <= value <= 4 for value in submission.responses.values()):
        raise ValueError("Questionnaire responses must be integers from 0 to 4")

    available_follow_ups = {
        question["id"]: question
        for question in get_follow_up_questions(
            submission.language,
            submission.responses,
        )
    }
    for question_id, value in submission.follow_up_answers.items():
        question = available_follow_ups.get(question_id)
        if question is None:
            raise ValueError(
                f"Follow-up {question_id!r} was not prompted by these answers"
            )
        allowed_values = get_follow_up_answer_options(question_id)
        if allowed_values is None or value not in allowed_values:
            raise ValueError(f"Invalid answer for follow-up {question_id!r}")


def get_questionnaire(language: Language) -> list[AssessmentQuestion]:
    return get_core_questions(language)


def get_questionnaire_follow_ups(
    submission: QuestionnaireSubmission,
) -> list[AssessmentQuestion]:
    _validate_submission(submission)
    return get_follow_up_questions(submission.language, submission.responses)


def assess_questionnaire(
    submission: QuestionnaireSubmission,
) -> QuestionnaireAssessmentResponse:
    _validate_submission(submission)
    language: Language = submission.language
    observations = [
        SelfReportedObservation(
            question_id=question_id,
            response_value=value,
            explanation=_OBSERVATION_COPY[language][question_id],
        )
        for question_id, value in submission.responses.items()
        if (
            (question_id in {"distress_today", "daily_impact", "support_access"} and value >= 3)
            or (question_id == "coping_confidence" and value <= 1)
        )
    ]
    total_questions = len(get_core_questions(language))
    answered_questions = len(submission.responses)
    completeness = round(answered_questions / total_questions * 100)

    return QuestionnaireAssessmentResponse(
        assessment_type="non_diagnostic_wellbeing_check_in",
        language=language,
        answered_questions=answered_questions,
        total_questions=total_questions,
        response_completeness_percent=completeness,
        completeness_notice=(
            "Response completeness only; this percentage is not model "
            "confidence, clinical certainty, or a measure of distress."
            if language == "en"
            else "यह केवल बताता है कि कितने सवालों के जवाब मिले; यह मॉडल की "
            "निश्चितता, चिकित्सीय निष्कर्ष या परेशानी का माप नहीं है।"
        ),
        observations=observations,
        emotional_language=analyze_emotion_cues(submission.reflection or ""),
        follow_up_questions=[
            question
            for question in get_follow_up_questions(language, submission.responses)
            if question["id"] not in submission.follow_up_answers
        ],
        data_handling="not_stored",
        limitations=_LIMITATIONS[language],
    )
