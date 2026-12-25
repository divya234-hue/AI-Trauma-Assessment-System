"""Case storage, rule-based assessment and the human review workflow."""

from datetime import date, datetime, time
from typing import Literal

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from ai_engine.assessment.explanation import TextAnalysis, analyze_text
from backend.app.models import (
    Assessment,
    AuditEvent,
    Case,
    IndicatorCorrection,
    Review,
    ReviewNote,
    User,
)
from backend.app.models.case import utc_now
from backend.app.schemas.workspace import (
    AssessmentRecord,
    CaseCreate,
    CaseDetail,
    CaseListItem,
    CasePage,
    CasePermissions,
    CorrectionUpdate,
    ReviewRecord,
    ReviewUpdate,
    TextAnalysisRequest,
)
from backend.app.security.permissions import (
    ADMINISTRATOR,
    OPERATOR,
    visible_cases,
)
from backend.app.services.audit_service import record_event, to_activity


ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "pending": ("in_review",),
    "in_review": ("reviewed", "further_review"),
    "further_review": ("in_review",),
    "reviewed": ("in_review",),
}

SortField = Literal["case_id", "created_at", "language", "status"]


class CaseNotFoundError(LookupError):
    """No stored case has the requested ID."""


class ReviewConflictError(ValueError):
    """The change is not valid in the review's current state."""


def day_range(column, date_from: date | None, date_to: date | None) -> list:
    """Inclusive UTC-day conditions for a timestamp column."""
    conditions = []
    if date_from:
        conditions.append(column >= datetime.combine(date_from, time.min))
    if date_to:
        # End of day rather than "next day", which overflows for date.max.
        conditions.append(column <= datetime.combine(date_to, time.max))
    return conditions


def get_case(session: Session, case_id: str) -> Case:
    case = session.scalar(select(Case).where(Case.case_id == case_id))
    if case is None:
        raise CaseNotFoundError(case_id)
    return case


SELF_HARM = "self_harm_wording"
# The first engine version with rules for self-harm wording.
SELF_HARM_RULES_SINCE = 3


def self_harm_flags(case: Case, status: str) -> tuple[bool, bool]:
    """(read_now, checked) for a case, worked out from its decrypted result.

    Nothing is stored: the flag must not sit unencrypted next to the case.
    read_now holds for any match, even a negated one, until the review is
    complete. checked is False when no analysis can have looked for the words.
    """
    latest = case.assessments[-1] if case.assessments else None
    if latest is None:
        return False, False
    try:
        checked = int(latest.engine_version.split(".")[0]) >= SELF_HARM_RULES_SINCE
    except ValueError:
        checked = False
    found = any(
        item.get("indicator") == SELF_HARM
        for item in latest.result.get("evidence", [])
    )
    return found and status != "reviewed", checked


def _list_fields(case: Case, status: str, analyzed: bool) -> dict:
    read_now, checked = self_harm_flags(case, status)
    return {
        "case_id": case.case_id,
        "language": case.language,
        "source": case.source,
        "data_label": case.data_label,
        "created_at": case.created_at,
        "review_status": status,
        "analyzed": analyzed,
        "read_now": read_now,
        "self_harm_checked": checked,
    }


def _case_rows() -> Select:
    return (
        select(Case, Review.status, Case.assessments.any())
        .join(Case.review)
        .options(selectinload(Case.assessments))
    )


def list_cases(
    session: Session,
    user: User,
    *,
    search: str = "",
    language: str | None = None,
    status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    sort: SortField = "case_id",
    descending: bool = False,
    page: int = 1,
    page_size: int = 10,
    read_now_first: bool = False,
) -> CasePage:
    conditions = [visible_cases(user), *day_range(Case.created_at, date_from, date_to)]
    if search:
        conditions.append(Case.case_id.icontains(search, autoescape=True))
    if language:
        conditions.append(Case.language == language)
    if status:
        conditions.append(Review.status == status)

    total = session.scalar(
        select(func.count(Case.id)).join(Case.review).where(*conditions)
    )
    column = Review.status if sort == "status" else getattr(Case, sort)
    query = (
        _case_rows()
        .where(*conditions)
        .order_by(column.desc() if descending else column, Case.id)
    )
    start = (page - 1) * page_size
    if read_now_first:
        # The flag lives only in encrypted results, so the database cannot
        # sort by it: every matching case is read, then the page is cut.
        items = [CaseListItem(**_list_fields(*row)) for row in session.execute(query)]
        items.sort(key=lambda item: not item.read_now)
        items = items[start : start + page_size]
    else:
        rows = session.execute(query.limit(page_size).offset(start))
        items = [CaseListItem(**_list_fields(*row)) for row in rows]
    return CasePage(
        items=items,
        total=total or 0,
        page=page,
        page_size=page_size,
    )


def recent_cases(session: Session, user: User, limit: int = 5) -> list[CaseListItem]:
    rows = session.execute(
        _case_rows()
        .where(visible_cases(user))
        .order_by(Review.updated_at.desc(), Case.id)
        .limit(limit)
    )
    return [CaseListItem(**_list_fields(*row)) for row in rows]


def may_delete(case: Case, user: User) -> bool:
    """An operator may withdraw an own case until someone starts its review."""
    return user.role == ADMINISTRATOR or (
        user.role == OPERATOR
        and case.created_by_id == user.id
        and case.review.status == "pending"
    )


def get_case_detail(session: Session, case_id: str, user: User) -> CaseDetail:
    case = get_case(session, case_id)
    latest = case.assessments[-1] if case.assessments else None
    return CaseDetail(
        **_list_fields(case, case.review.status, latest is not None),
        text=case.text,
        submitted_by=case.created_by.display_name if case.created_by else None,
        permissions=CasePermissions(
            analyze=True,
            review=user.role != OPERATOR,
            delete=may_delete(case, user),
        ),
        latest_assessment=(
            AssessmentRecord.model_validate(latest) if latest else None
        ),
        assessment_count=len(case.assessments),
        review=ReviewRecord.model_validate(case.review),
        allowed_statuses=list(ALLOWED_TRANSITIONS[case.review.status]),
        history=[to_activity(event) for event in reversed(case.audit_events)],
    )


def _next_case_id(session: Session, row_id: int) -> str:
    """The row number, unless a user case, even a deleted one, reached it."""
    prefix = "SYN-USR-"
    used = session.scalars(
        select(Case.case_id)
        .where(Case.case_id.startswith(prefix))
        .union(
            select(AuditEvent.detail).where(
                AuditEvent.action == "case_deleted",
                AuditEvent.detail.startswith(prefix),
            )
        )
    )
    highest = max((int(value.removeprefix(prefix)) for value in used), default=0)
    return f"{prefix}{max(row_id, highest + 1):04d}"


def create_case(session: Session, payload: CaseCreate, user: User) -> CaseDetail:
    case = Case(
        case_id="pending",
        language=payload.language,
        text=payload.text,
        source="user_created",
        review=Review(),
        created_by_id=user.id,
    )
    session.add(case)
    session.flush()
    case.case_id = _next_case_id(session, case.id)
    record_event(session, "case_created", case=case)
    if payload.run_analysis:
        _add_assessment(session, case)
    session.commit()
    return get_case_detail(session, case.case_id, user)


def analyze_submission(payload: TextAnalysisRequest) -> TextAnalysis:
    result = analyze_text(payload.text)
    detected = result["language"]["language"]
    if payload.language not in ("auto", detected):
        result["uncertainty"].append(
            f"You selected {payload.language}, but the text was identified as "
            f"{detected}. The same keyword list covers all three languages."
        )
    return result


def _add_assessment(session: Session, case: Case) -> None:
    result = analyze_text(case.text)
    case.assessments.append(
        Assessment(engine_version=result["engine_version"], result=dict(result))
    )
    # Counts as a change for "recent cases" and the retention limit.
    case.review.updated_at = utc_now()
    record_event(
        session,
        "analysis_run",
        f"{result['engine_name']} {result['engine_version']}",
        case,
    )


def assess_case(session: Session, case_id: str, user: User) -> CaseDetail:
    _add_assessment(session, get_case(session, case_id))
    session.commit()
    return get_case_detail(session, case_id, user)


def update_review(
    session: Session, case_id: str, payload: ReviewUpdate, user: User
) -> CaseDetail:
    case = get_case(session, case_id)
    review = case.review

    if payload.conclusion is not None or payload.support_pathways is not None:
        if review.status != "in_review":
            raise ReviewConflictError(
                "Start or reopen the review before editing its conclusion"
            )
        if payload.conclusion is not None:
            review.conclusion = payload.conclusion
        if payload.support_pathways is not None:
            review.support_pathways = sorted(set(payload.support_pathways))
        record_event(session, "conclusion_saved", case=case)

    if payload.status is not None:
        if payload.status not in ALLOWED_TRANSITIONS[review.status]:
            raise ReviewConflictError(
                f"A review cannot move from {review.status} to {payload.status}"
            )
        if payload.status == "reviewed" and not review.conclusion:
            raise ReviewConflictError(
                "Write a human conclusion before completing the review"
            )
        record_event(
            session, "status_changed", f"{review.status} to {payload.status}", case
        )
        review.status = payload.status
        review.completed_at = utc_now() if payload.status == "reviewed" else None

    review.reviewer_id = user.id
    review.updated_at = utc_now()
    session.commit()
    return get_case_detail(session, case_id, user)


def add_note(session: Session, case_id: str, text: str, user: User) -> CaseDetail:
    case = get_case(session, case_id)
    case.review.notes.append(ReviewNote(text=text, author_id=user.id))
    case.review.updated_at = utc_now()
    record_event(session, "note_added", case=case)
    session.commit()
    return get_case_detail(session, case_id, user)


def correct_indicator(
    session: Session,
    case_id: str,
    indicator: str,
    payload: CorrectionUpdate,
    user: User,
) -> CaseDetail:
    case = get_case(session, case_id)
    review = case.review
    if review.status != "in_review":
        raise ReviewConflictError(
            "Start or reopen the review before correcting indicators"
        )
    detected = bool(
        case.assessments and indicator in case.assessments[-1].result["indicators"]
    )
    if detected == (payload.decision == "added"):
        raise ReviewConflictError(
            "Detected indicators can be confirmed or rejected; "
            "undetected ones can be added"
        )

    correction = next(
        (item for item in review.corrections if item.indicator == indicator), None
    )
    if correction is None:
        correction = IndicatorCorrection(indicator=indicator)
        review.corrections.append(correction)
    correction.decision = payload.decision
    correction.reason = payload.reason
    correction.author_id = user.id
    correction.updated_at = review.updated_at = utc_now()
    record_event(
        session, "indicator_corrected", f"{indicator}: {payload.decision}", case
    )
    session.commit()
    return get_case_detail(session, case_id, user)
