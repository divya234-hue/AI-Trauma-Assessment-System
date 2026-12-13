"""Assessment orchestration for the fixed synthetic dataset."""

from ai_engine.assessment.svi_calculator import calculate_svi
from ai_engine.nlp.indicator_detection import detect_indicators
from backend.app.api.dependencies import get_synthetic_cases
from backend.app.schemas.assessment import AssessmentResponse, SyntheticCaseOption


class SyntheticCaseNotFoundError(LookupError):
    """Raised when a requested synthetic case ID is not in the dataset."""


def list_synthetic_cases() -> list[SyntheticCaseOption]:
    return [
        SyntheticCaseOption(case_id=case["case_id"], language=case["language"])
        for case in get_synthetic_cases().values()
    ]


def assess_synthetic_case(case_id: str) -> AssessmentResponse:
    case = get_synthetic_cases().get(case_id)
    if case is None:
        raise SyntheticCaseNotFoundError(case_id)

    indicators = detect_indicators(case["text"])
    score = calculate_svi(indicators, synthetic=case["synthetic"])
    return AssessmentResponse(
        case_id=case["case_id"],
        language=case["language"],
        detected_indicators=indicators,
        **score,
    )
