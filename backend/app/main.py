"""Local FastAPI entry point for the academic prototype."""

from fastapi import FastAPI

from backend.app.api.routes.assessment import router as assessment_router
from backend.app.schemas.assessment import HealthResponse


app = FastAPI(
    title="Synthetic Stress Support Prototype",
    description=(
        "Academic support and triage prototype using fictional examples only. "
        "It is not a clinical diagnostic or safety decision tool."
    ),
    version="0.1.0",
)

app.include_router(assessment_router, prefix="/api/v1")


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        data_mode="synthetic_only",
        human_review_required=True,
    )
