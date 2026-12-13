"""Small bilingual lexical cues; this is not a trained sentiment model."""

from typing import Literal, TypedDict

from ai_engine.nlp.text_preprocessing import tokenize_text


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

_NEGATIONS = {
    "not", "never", "no", "don't", "doesn't", "didn't", "नहीं", "नही",
    "न", "मत", "nahi", "nahin", "mat",
}


def analyze_emotion_cues(text: str) -> EmotionAnalysis:
    """Extract literal emotion-related words, skipping nearby simple negations."""
    tokens = tokenize_text(text)
    cues: list[EmotionCue] = []

    for category, language_phrases in _CUE_PHRASES.items():
        evidence: list[str] = []
        seen: set[str] = set()
        phrases = [
            tokenize_text(phrase)
            for language in ("en", "hi")
            for phrase in language_phrases[language]
        ]
        phrases.sort(key=len, reverse=True)

        index = 0
        while index < len(tokens):
            phrase = next(
                (
                    candidate
                    for candidate in phrases
                    if tokens[index : index + len(candidate)] == candidate
                ),
                None,
            )
            if phrase is None:
                index += 1
                continue

            end = index + len(phrase)
            context_before = tokens[max(0, index - 3) : index]
            context_after = tokens[end : end + 2]
            matched_text = " ".join(tokens[index:end])
            if (
                not _NEGATIONS.intersection(context_before + context_after)
                and matched_text not in seen
            ):
                evidence.append(matched_text)
                seen.add(matched_text)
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
