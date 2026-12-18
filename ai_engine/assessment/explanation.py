"""Explainable text analysis: every observation points at its source sentence."""

import re
from typing import Literal, TypedDict

from ai_engine.assessment.svi_calculator import calculate_svi
from ai_engine.nlp.emotion_analysis import EmotionAnalysis, analyze_emotion_cues
from ai_engine.nlp.indicator_detection import detect_indicators
from ai_engine.nlp.language_detection import LanguageDetection, detect_language
from ai_engine.nlp.text_preprocessing import NEGATIONS, tokenize_text


# Bump whenever keywords, rules or scoring change, so that stored results can
# be traced to the logic that produced them.
ENGINE_NAME = "sahaara-rules"
ENGINE_VERSION = "1.0.0"
SHORT_TEXT_TOKENS = 5


class EvidenceItem(TypedDict):
    indicator: str
    phrase: str
    sentence: str
    possibly_negated: bool


class TextAnalysis(TypedDict):
    engine_name: str
    engine_version: str
    method: Literal["keyword_rules"]
    sentence_count: int
    token_count: int
    language: LanguageDetection
    indicators: dict[str, list[str]]
    evidence: list[EvidenceItem]
    score: int
    maximum_possible_score: int
    emotional_language: EmotionAnalysis
    summary: str
    uncertainty: list[str]
    numeric_confidence: None
    human_review_required: Literal[True]
    limitations: list[str]


_LIMITATIONS = [
    "Keyword rules only: no trained or clinically validated model is used.",
    "Matches are possible language cues. They do not establish trauma, a "
    "clinical condition, what happened, or whether anyone is safe.",
    "Context, sarcasm, dialect, spelling and translation can be missed. No "
    "match does not mean there is no distress.",
]


def split_sentences(text: str) -> list[str]:
    """Split on Latin and Devanagari sentence endings and on line breaks."""
    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?।॥])\s+|\n+", text)
        if sentence.strip()
    ]


def _is_possibly_negated(tokens: list[str], phrase: list[str]) -> bool:
    """True when every occurrence has a negation just before or after it."""
    size = len(phrase)
    starts = [
        index
        for index in range(len(tokens) - size + 1)
        if tokens[index : index + size] == phrase
    ]
    return bool(starts) and all(
        NEGATIONS.intersection(
            tokens[max(0, start - 3) : start]
            + tokens[start + size : start + size + 2]
        )
        for start in starts
    )


def _collect_evidence(sentences: list[str]) -> list[EvidenceItem]:
    evidence: list[EvidenceItem] = []
    for sentence in sentences:
        tokens = tokenize_text(sentence)
        for indicator, phrases in detect_indicators(sentence).items():
            for phrase in dict.fromkeys(phrases):
                evidence.append(
                    {
                        "indicator": indicator,
                        "phrase": phrase,
                        "sentence": sentence,
                        "possibly_negated": _is_possibly_negated(
                            tokens, phrase.split()
                        ),
                    }
                )
    return evidence


def _summarize(evidence: list[EvidenceItem]) -> str:
    if not evidence:
        return (
            "No configured indicator phrases were matched. This is not "
            "evidence that the person is well or safe."
        )
    names = sorted({item["indicator"].replace("_", " ") for item in evidence})
    sentences = len({item["sentence"] for item in evidence})
    return (
        f"Phrases linked to {', '.join(names)} were matched in {sentences} "
        f"{'sentence' if sentences == 1 else 'sentences'}. A human reviewer "
        "must read the text and decide what it means."
    )


def _explain_uncertainty(
    token_count: int,
    language: LanguageDetection,
    evidence: list[EvidenceItem],
) -> list[str]:
    reasons = [
        "These rules produce no probability, so no confidence percentage is shown."
    ]
    if token_count < SHORT_TEXT_TOKENS:
        reasons.append("The text is very short, so there is little context.")
    if language["language"] == "Hinglish":
        reasons.append(
            "Hinglish spelling varies widely; differently spelled words are missed."
        )
    elif language["language"] == "Undetermined":
        reasons.append(
            "The language could not be identified as English, Hindi or Hinglish."
        )
    if any(item["possibly_negated"] for item in evidence):
        reasons.append(
            "At least one match is next to a negation and may mean the opposite."
        )
    if not evidence:
        reasons.append(
            "Nothing matched. Distress may still be expressed in other words."
        )
    return reasons


def analyze_text(text: str) -> TextAnalysis:
    """Run the full rule-based pipeline on fictional or synthetic text."""
    sentences = split_sentences(text)
    tokens = tokenize_text(text)
    if not tokens:
        raise ValueError("text must contain at least one word")

    language = detect_language(text)
    evidence = _collect_evidence(sentences)
    indicators: dict[str, list[str]] = {}
    for item in evidence:
        phrases = indicators.setdefault(item["indicator"], [])
        if item["phrase"] not in phrases:
            phrases.append(item["phrase"])
    count = calculate_svi(indicators, synthetic=True)

    return {
        "engine_name": ENGINE_NAME,
        "engine_version": ENGINE_VERSION,
        "method": "keyword_rules",
        "sentence_count": len(sentences),
        "token_count": len(tokens),
        "language": language,
        "indicators": indicators,
        "evidence": evidence,
        "score": count["score"],
        "maximum_possible_score": count["maximum_possible_score"],
        "emotional_language": analyze_emotion_cues(text),
        "summary": _summarize(evidence),
        "uncertainty": _explain_uncertainty(len(tokens), language, evidence),
        "numeric_confidence": None,
        "human_review_required": True,
        "limitations": list(_LIMITATIONS),
    }
