"""Counts computed from stored synthetic records; nothing is estimated."""

from collections import Counter
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models import Assessment, AuditEvent, Case, Review
from backend.app.schemas.workspace import (
    AnalyticsResponse,
    CountItem,
    DashboardResponse,
    DayCount,
)
from backend.app.services.case_service import day_range, recent_cases, to_activity


REVIEW_STATUSES = ("pending", "in_review", "further_review", "reviewed")


def _count_by(session: Session, column, conditions: list) -> dict[str, int]:
    rows = session.execute(
        select(column, func.count(Case.id))
        .select_from(Case)
        .join(Case.review)
        .where(*conditions)
        .group_by(column)
    )
    return {label: count for label, count in rows}


def _ranked(counts: dict[str, int]) -> list[CountItem]:
    return [
        CountItem(label=label, count=count)
        for label, count in sorted(
            counts.items(), key=lambda item: (-item[1], item[0])
        )
    ]


def _per_day(session: Session, column, conditions: list) -> list[DayCount]:
    day = func.date(column)
    rows = session.execute(
        select(day, func.count())
        .where(column.is_not(None), *conditions)
        .group_by(day)
        .order_by(day)
    )
    return [DayCount(day=value, count=count) for value, count in rows]


def get_analytics(
    session: Session, date_from: date | None, date_to: date | None
) -> AnalyticsResponse:
    """Case figures use the case's added date; trends use the event's date."""
    in_range = day_range(Case.created_at, date_from, date_to)
    by_status = _count_by(session, Review.status, in_range)
    total = sum(by_status.values())
    reviewed = by_status.get("reviewed", 0)

    latest_ids = select(func.max(Assessment.id)).group_by(Assessment.case_pk)
    results = session.scalars(
        select(Assessment.result)
        .join(Assessment.case)
        .where(Assessment.id.in_(latest_ids), *in_range)
    ).all()
    indicators = Counter(
        name.replace("_", " ") for result in results for name in result["indicators"]
    )

    return AnalyticsResponse(
        data_label="synthetic",
        total_cases=total,
        analyzed_cases=len(results),
        reviewed_cases=reviewed,
        completion_percent=round(reviewed / total * 100) if total else None,
        cases_by_language=_ranked(_count_by(session, Case.language, in_range)),
        cases_by_status=[
            CountItem(label=status, count=by_status.get(status, 0))
            for status in REVIEW_STATUSES
        ],
        cases_by_source=_ranked(_count_by(session, Case.source, in_range)),
        indicators=_ranked(indicators),
        analyses_per_day=_per_day(
            session,
            Assessment.created_at,
            day_range(Assessment.created_at, date_from, date_to),
        ),
        reviews_completed_per_day=_per_day(
            session,
            Review.completed_at,
            day_range(Review.completed_at, date_from, date_to),
        ),
    )


def get_dashboard(session: Session) -> DashboardResponse:
    analytics = get_analytics(session, None, None)
    events = session.scalars(
        select(AuditEvent).order_by(AuditEvent.id.desc()).limit(8)
    )
    return DashboardResponse(
        total_cases=analytics.total_cases,
        awaiting_review=analytics.total_cases - analytics.reviewed_cases,
        reviewed=analytics.reviewed_cases,
        analyzed=analytics.analyzed_cases,
        cases_by_language=analytics.cases_by_language,
        recent_cases=recent_cases(session),
        recent_activity=[to_activity(event) for event in events],
    )
