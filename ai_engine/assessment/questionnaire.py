"""Bilingual, non-diagnostic self-check prompts and conditional follow-ups."""

from typing import Literal, TypedDict


Language = Literal["en", "hi"]


class QuestionOption(TypedDict):
    value: int | str
    label: str


class AssessmentQuestion(TypedDict):
    id: str
    prompt: str
    response_type: Literal["scale_0_4", "single_choice"]
    options: list[QuestionOption]
    required: bool


_SCALE_LABELS = {
    "en": ("Not at all", "A little", "Somewhat", "Quite a bit", "Very much"),
    "hi": ("बिल्कुल नहीं", "थोड़ा", "कुछ हद तक", "काफ़ी", "बहुत ज़्यादा"),
}

_CORE_QUESTIONS = {
    "en": (
        ("distress_today", "How difficult have your feelings felt to manage today?"),
        ("daily_impact", "How much have stress or feelings affected your usual routine today?"),
        ("support_access", "How difficult does it feel to reach support you would like right now?"),
        ("coping_confidence", "How confident do you feel about finding one small thing that may help right now?"),
    ),
    "hi": (
        ("distress_today", "आज अपनी भावनाओं को संभालना आपको कितना कठिन लगा?"),
        ("daily_impact", "आज तनाव या भावनाओं का आपकी सामान्य दिनचर्या पर कितना असर पड़ा?"),
        ("support_access", "अभी अपनी पसंद की सहायता तक पहुँचना आपको कितना कठिन लग रहा है?"),
        ("coping_confidence", "अभी अपने लिए कोई छोटी-सी मददगार चीज़ ढूँढ पाने का आपको कितना भरोसा है?"),
    ),
}

_FOLLOW_UPS = {
    "impact_support": {
        "en": (
            "What would feel most helpful for your routine right now?",
            ("A pause or rest", "A simple grounding activity", "Talking with someone", "I am not sure"),
        ),
        "hi": (
            "अभी आपकी दिनचर्या में कौन-सी चीज़ सबसे ज़्यादा मदद करेगी?",
            ("थोड़ा रुकना या आराम", "ध्यान को वर्तमान में लाने का सरल अभ्यास", "किसी से बात करना", "अभी निश्चित नहीं"),
        ),
        "values": ("rest", "grounding", "talk", "unsure"),
    },
    "support_preference": {
        "en": (
            "What kind of support, if any, would you prefer?",
            ("Someone I trust", "A qualified professional", "Private, self-guided support", "I am not sure"),
        ),
        "hi": (
            "अगर सहायता चाहिए, तो किस तरह की सहायता आपको ठीक लगेगी?",
            ("कोई भरोसेमंद व्यक्ति", "कोई योग्य विशेषज्ञ", "निजी सहायता, जिसे मैं खुद अपना सकूँ", "अभी निश्चित नहीं"),
        ),
        "values": ("trusted_person", "professional", "self_guided", "unsure"),
    },
    "coping_next_step": {
        "en": (
            "Would you like to explore one small next step?",
            ("A grounding activity", "A gentle breathing exercise", "Talking with someone I trust", "Not right now"),
        ),
        "hi": (
            "क्या अभी एक छोटा कदम आज़माना ठीक लगेगा?",
            ("ध्यान को वर्तमान में लाने का अभ्यास", "धीरे-धीरे साँस लेने का अभ्यास", "किसी भरोसेमंद व्यक्ति से बात", "अभी नहीं"),
        ),
        "values": ("grounding", "breathing", "trusted_person", "unsure"),
    },
}


def _scale_options(language: Language) -> list[QuestionOption]:
    return [
        {"value": value, "label": label}
        for value, label in enumerate(_SCALE_LABELS[language])
    ]


def get_core_questions(language: Language) -> list[AssessmentQuestion]:
    """Return non-leading, present-focused questions in the selected language."""
    return [
        {
            "id": question_id,
            "prompt": prompt,
            "response_type": "scale_0_4",
            "options": _scale_options(language),
            "required": False,
        }
        for question_id, prompt in _CORE_QUESTIONS[language]
    ]


def get_follow_up_questions(
    language: Language,
    responses: dict[str, int],
) -> list[AssessmentQuestion]:
    """Offer optional next-step questions based only on the person's answers."""
    triggered_ids: list[str] = []
    if responses.get("daily_impact", -1) >= 3:
        triggered_ids.append("impact_support")
    if responses.get("support_access", -1) >= 3:
        triggered_ids.append("support_preference")
    if responses.get("coping_confidence", 5) <= 1:
        triggered_ids.append("coping_next_step")

    questions: list[AssessmentQuestion] = []
    for question_id in triggered_ids:
        follow_up = _FOLLOW_UPS[question_id]
        prompt, labels = follow_up[language]
        questions.append(
            {
                "id": question_id,
                "prompt": prompt,
                "response_type": "single_choice",
                "options": [
                    {"value": value, "label": label}
                    for value, label in zip(follow_up["values"], labels)
                ],
                "required": False,
            }
        )
    return questions


def get_follow_up_answer_options(question_id: str) -> set[str] | None:
    """Return the allowed values for a follow-up, or None for an unknown ID."""
    follow_up = _FOLLOW_UPS.get(question_id)
    if follow_up is None:
        return None
    return set(follow_up["values"])
