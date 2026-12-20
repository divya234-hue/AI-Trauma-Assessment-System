"""Small bilingual lexical cues; this is not a trained sentiment model."""

from typing import Literal, TypedDict

from ai_engine.nlp.negation import PhraseLanguage, is_negated
from ai_engine.nlp.spelling import canonical_token
from ai_engine.nlp.text_preprocessing import tokenize_text, tokenize_with_spans


class EmotionCue(TypedDict):
    category: Literal["distress_related", "supportive"]
    evidence: list[str]


class EmotionAnalysis(TypedDict):
    method: Literal["bilingual_keyword_heuristic"]
    cues: list[EmotionCue]
    limitations: str


_CUE_PHRASES: dict[str, dict[str, tuple[str, ...]]] = {
    "distress_related": {
        "en": (
            "anxious", "afraid", "scared", "worried", "nervous", "sad",
            "lonely", "hopeless", "angry", "frustrated", "overwhelmed",
            "stressed", "exhausted", "tired",
        ),
        "hi": (
            "डर", "डर लगता", "चिंता", "चिंतित", "घबराहट", "घबराया",
            "घबराई", "उदास", "दुखी", "अकेला", "अकेली", "निराश",
            "गुस्सा", "नाराज़", "परेशान", "बेचैन", "थकान", "थका", "थकी",
            "pareshan", "bechain", "chinta", "ghabrahat", "udaas", "dukhi",
            "akela", "akeli", "nirash", "gussa", "thaka", "thaki",
        ),
    },
    "supportive": {
        "en": ("calm", "hopeful", "supported", "okay", "better", "safe"),
        "hi": (
            "शांत", "उम्मीद", "ठीक", "बेहतर", "सहारा", "सुरक्षित",
            "theek", "behtar", "ummeed", "sukoon",
        ),
    },
}


def analyze_emotion_cues(text: str) -> EmotionAnalysis:
    """Extract literal emotion-related words, skipping negated ones.

    This is vocabulary only. It is reported apart from indicator evidence.
    """
    spans = tokenize_with_spans(text)
    words = [canonical_token(span.token) for span in spans]
    cues: list[EmotionCue] = []

    for category, language_phrases in _CUE_PHRASES.items():
        evidence: list[str] = []
        phrases: list[tuple[list[str], PhraseLanguage]] = [
            ([canonical_token(token) for token in tokenize_text(phrase)], language)
            for key, language in (("en", "english"), ("hi", "hindi"))
            for phrase in language_phrases[key]
        ]
        phrases.sort(key=lambda item: len(item[0]), reverse=True)

        index = 0
        while index < len(words):
            found = next(
                (
                    item
                    for item in phrases
                    if words[index : index + len(item[0])] == item[0]
                ),
                None,
            )
            if found is None:
                index += 1
                continue
            end = index + len(found[0])
            matched_text = " ".join(span.token for span in spans[index:end])
            if matched_text not in evidence and not is_negated(
                spans, index, end, found[1]
            ):
                evidence.append(matched_text)
            index = end

        if evidence:
            cues.append({"category": category, "evidence": evidence})

    return {
        "method": "bilingual_keyword_heuristic",
        "cues": cues,
        "limitations": (
            "These are literal language cues only, not a sentiment or emotion "
            "diagnosis. Negation, context, dialect, spelling, and translation "
            "may be missed; absence of a cue does not indicate wellbeing."
        ),
    }
