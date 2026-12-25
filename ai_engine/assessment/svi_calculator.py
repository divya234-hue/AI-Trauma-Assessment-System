"""Experimental indicator-count scoring for synthetic examples only."""

from typing import Literal, TypedDict

from ai_engine.nlp.indicator_detection import INDICATOR_PATTERNS


# Self-harm wording asks a person to read the text now. It must never become
# part of a number, so it is left out of the count.
NOT_COUNTED = frozenset({"self_harm_wording"})


class SVIResult(TypedDict):
    score: int
    maximum_possible_score: int
    score_type: Literal["unique_indicator_count"]
    indicators_counted: list[str]
    risk_category: None
    data_label: Literal["synthetic"]
    experimental: Literal[True]
    clinically_validated: Literal[False]
    human_review_required: Literal[True]
    explanation: str


def calculate_svi(
    indicators: dict[str, list[str]],
    *,
    synthetic: bool,
) -> SVIResult:
    """Count unique matched indicator types without assigning risk categories."""
    if synthetic is not True:
        raise ValueError("SVI scoring accepts synthetic examples only")
    if not isinstance(indicators, dict):
        raise TypeError("indicators must be a dictionary from detect_indicators")

    counted: list[str] = []
    for indicator, evidence in indicators.items():
        if indicator not in INDICATOR_PATTERNS:
            raise ValueError(f"unsupported indicator: {indicator!r}")
        if not isinstance(evidence, list) or any(
            not isinstance(item, str) or not item.strip()
            for item in evidence
        ):
            raise ValueError(
                f"evidence for {indicator!r} must be a list of non-empty strings"
            )
        if evidence and indicator not in NOT_COUNTED:
            counted.append(indicator)

    counted.sort()
    score = len(counted)
    maximum_score = len(INDICATOR_PATTERNS) - len(NOT_COUNTED)
    return {
        "score": score,
        "maximum_possible_score": maximum_score,
        "score_type": "unique_indicator_count",
        "indicators_counted": counted,
        "risk_category": None,
        "data_label": "synthetic",
        "experimental": True,
        "clinically_validated": False,
        "human_review_required": True,
        "explanation": (
            f"Experimental count only: {score} of {maximum_score} indicator "
            "types matched. Self-harm wording is never counted. No risk "
            "category is assigned. This is not a "
            "diagnosis or safety decision; trained human review is required."
        ),
    }
