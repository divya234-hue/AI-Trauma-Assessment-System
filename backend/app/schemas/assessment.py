"""Typed API responses for synthetic-only assessment endpoints."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]
    data_mode: Literal["synthetic_only"]
    human_review_required: Literal[True]


class SyntheticCaseOption(BaseModel):
    case_id: str
    language: str
    data_label: Literal["synthetic"] = "synthetic"


class AssessmentResponse(BaseModel):
    case_id: str
    language: str
    detected_indicators: dict[str, list[str]]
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
