"""Explainable text analysis: every observation points at its source sentence."""

import re
from typing import Literal, NotRequired, TypedDict

from ai_engine.assessment.svi_calculator import calculate_svi
from ai_engine.nlp.emotion_analysis import EmotionAnalysis, analyze_emotion_cues
from ai_engine.nlp.indicator_detection import MatchStatus, find_indicator_matches
from ai_engine.nlp.language_detection import LanguageDetection, detect_language
from ai_engine.nlp.text_preprocessing import tokenize_text


# Bump whenever keywords, rules or scoring change, so that stored results can
# be traced to the logic that produced them.
ENGINE_NAME = "sahaara-rules"
ENGINE_VERSION = "3.1.0"
SHORT_TEXT_TOKENS = 5
_SENTENCE_BREAK = re.compile(r"(?<=[.!?।॥])\s+|\n+")


class EvidenceItem(TypedDict):
    indicator: str
    phrase: str
    sentence: str
    possibly_negated: bool
    # Version 1 results stored in the database have none of the fields below.
    source: NotRequired[Literal["phrase_rule"]]
    listed_phrase: NotRequired[str]
    start: NotRequired[int]
    end: NotRequired[int]
    status: NotRequired[MatchStatus]
    note: NotRequired[str]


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
    "The phrase list covers nine topics only and has no rule for judging how "
    "urgent something is.",
    "Self-harm wording is matched only so that a person reads the text at once. "
    "It is not a diagnosis, a score or a risk level, and it is never counted.",
]
SELF_HARM = "self_harm_wording"
SELF_HARM_NOTICE = (
    "Self-harm wording was found. A person must read this text now and follow "
    "the helpline's own procedures; do not wait for the review queue."
)


def split_sentences(text: str) -> list[str]:
    """Split on Latin and Devanagari sentence endings and on line breaks."""
    return [
        sentence.strip()
        for sentence in _SENTENCE_BREAK.split(text)
        if sentence.strip()
    ]


def _sentence_at(text: str, start: int, end: int) -> str:
    """Return the sentence that holds text[start:end]."""
    begin = 0
    for match in _SENTENCE_BREAK.finditer(text):
        if match.start() >= end:
            return text[begin : match.start()].strip()
        if match.end() <= start:
            begin = match.end()
    return text[begin:].strip()


def _collect_evidence(text: str) -> list[EvidenceItem]:
    return [
        {
            **match,
            "sentence": _sentence_at(text, match["start"], match["end"]),
            "source": "phrase_rule",
            "possibly_negated": match["status"] == "negated",
        }
        for match in find_indicator_matches(text)
    ]


def _summarize(evidence: list[EvidenceItem]) -> str:
    # Shown even when the wording looks negated: the rule can be wrong.
    if any(item["indicator"] == SELF_HARM for item in evidence):
        return f"{SELF_HARM_NOTICE} {_summarize_matches(evidence)}"
    return _summarize_matches(evidence)


def _summarize_matches(evidence: list[EvidenceItem]) -> str:
    counted = [item for item in evidence if item["status"] == "evidence"]
    set_aside = len(evidence) - len(counted)
    ending = (
        f" {set_aside} more {'match was' if set_aside == 1 else 'matches were'} set "
        "aside as probably negated, everyday language or unclear; check that too."
        if set_aside
        else ""
    )
    if not counted:
        return (
            "No configured indicator phrases were matched as evidence. This is "
            "not evidence that the person is well or safe." + ending
        )
    names = sorted({item["indicator"].replace("_", " ") for item in counted})
    sentences = len({item["sentence"] for item in counted})
    return (
        f"Phrases linked to {', '.join(names)} were matched in {sentences} "
        f"{'sentence' if sentences == 1 else 'sentences'}. A human reviewer "
        "must read the text and decide what it means." + ending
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
            "Hinglish spelling varies widely. Common variants are recognized, "
            "others are missed."
        )
    elif language["language"] == "Undetermined":
        reasons.append(
            "The language could not be identified as English, Hindi or Hinglish."
        )
    statuses = {item["status"] for item in evidence}
    if "negated" in statuses:
        reasons.append(
            "At least one match is next to a negation and may mean the opposite."
        )
    if "everyday_meaning" in statuses:
        reasons.append(
            "At least one match looks like everyday language. The rule that "
            "decided this can be wrong."
        )
    if "unclear" in statuses:
        reasons.append(
            "At least one violence word has no person named as the one it "
            "happens to. It is not counted, but it may still describe harm."
        )
    if "evidence" not in statuses:
        reasons.append(
            "Nothing counts as evidence. Distress may still be expressed in "
            "other words."
        )
    return reasons


def analyze_text(text: str) -> TextAnalysis:
    """Run the full rule-based pipeline on fictional or synthetic text."""
    sentences = split_sentences(text)
    tokens = tokenize_text(text)
    if not tokens:
        raise ValueError("text must contain at least one word")

    language = detect_language(text)
    evidence = _collect_evidence(text)
    indicators: dict[str, list[str]] = {}
    for item in evidence:
        if item["status"] != "evidence":
            continue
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
