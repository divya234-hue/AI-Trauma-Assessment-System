"""Experimental text models: saved evaluation figures and predictions on request."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from backend.app.schemas.workspace import TextAnalysisRequest
from backend.app.services import model_service


router = APIRouter(prefix="/models", tags=["models"])


class WordEffect(BaseModel):
    word: str
    effect: float


class SentencePrediction(BaseModel):
    sentence: str
    label: Literal[
        "distress_wording", "no_distress_wording", "uncertain", "not_recognized"
    ]
    probability: float | None
    words: list[WordEffect]
    explained: bool


class ModelPrediction(BaseModel):
    id: str
    title: str
    reason: str | None
    sentences: list[SentencePrediction] | None


class PredictionResponse(BaseModel):
    models: list[ModelPrediction]
    agreement: list[Literal["agree", "disagree", "uncertain"] | None]
    sentences_not_checked: int
    source: Literal["trained_model"]
    experimental: Literal[True]


class ModelAvailability(BaseModel):
    id: str
    title: str
    reason: str | None


class ModelOverview(BaseModel):
    # Written by ml.evaluation.build_registry; None until it has been run.
    registry: dict | None
    available: list[ModelAvailability]


@router.get("", response_model=ModelOverview)
def get_models() -> dict:
    return model_service.overview()


@router.post("/predict", response_model=PredictionResponse)
def predict(request: TextAnalysisRequest) -> dict:
    """Predict sentence by sentence. Nothing is stored."""
    return model_service.predict(request.text)
