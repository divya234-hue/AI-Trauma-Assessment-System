"""Read-only assessment routes for fictional sample cases."""

from fastapi import APIRouter, HTTPException, status

from backend.app.schemas.assessment import AssessmentResponse, SyntheticCaseOption
from backend.app.services.assessment_service import (
    SyntheticCaseNotFoundError,
    assess_synthetic_case,
    list_synthetic_cases,
)


router = APIRouter(prefix="/assessments", tags=["assessments"])


@router.get("/synthetic-cases", response_model=list[SyntheticCaseOption])
def get_synthetic_case_options() -> list[SyntheticCaseOption]:
    return list_synthetic_cases()


@router.get(
    "/{case_id}",
    response_model=AssessmentResponse,
    responses={404: {"description": "Synthetic case was not found"}},
)
def get_synthetic_assessment(case_id: str) -> AssessmentResponse:
    try:
        return assess_synthetic_case(case_id)
    except SyntheticCaseNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Synthetic case not found",
        ) from error
