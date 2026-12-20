"""Counts computed from stored synthetic records; nothing is estimated."""

from collections import Counter
from datetime import date
from statistics import median

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from backend.app.models import Assessment, AudioRun, AuditEvent, Case, Review, User
from backend.app.schemas.workspace import (
    AnalyticsResponse,
    AudioStatistics,
    CountItem,
    DashboardResponse,
    DayCount,
)
from backend.app.security.permissions import OPERATOR, visible_cases
from backend.app.services.audit_service import ACCOUNT_ACTIONS, to_activity
from backend.app.services.case_service import day_range, recent_cases


REVIEW_STATUSES = ("pending", "in_review", "further_review", "reviewed")
REVIEW_ACTIONS = (
    "status_changed",
    "conclusion_saved",
    "note_added",
    "indicator_corrected",
)
BEFORE_ACCOUNTS = "Before accounts"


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
    """Count rows of a table that belongs to a case, such as Review."""
    day = func.date(column)
    rows = session.execute(
        select(day, func.count())
        .join(column.class_.case)
        .where(column.is_not(None), *conditions)
        .group_by(day)
        .order_by(day)
    )
    return [DayCount(day=value, count=count) for value, count in rows]


def _audio_statistics(
    session: Session, user: User, date_from: date | None, date_to: date | None
) -> AudioStatistics:
    conditions = day_range(AudioRun.created_at, date_from, date_to)
    if user.role == OPERATOR:
        conditions.append(AudioRun.user_id == user.id)
    runs = session.scalars(select(AudioRun).where(*conditions)).all()
    transcribed = [run for run in runs if run.processing_seconds is not None]
    return AudioStatistics(
        attempts=len(runs),
        audio_minutes=round(sum(run.duration_seconds or 0 for run in runs) / 60, 1),
        median_processing_seconds=(
            round(median(run.processing_seconds for run in transcribed), 1)
            if transcribed
            else None
        ),
        by_outcome=_ranked(Counter(run.status for run in runs)),
        by_language=_ranked(Counter(run.language for run in transcribed)),
        by_quality=_ranked(Counter(run.quality for run in transcribed)),
    )


def get_analytics(
    session: Session, user: User, date_from: date | None, date_to: date | None
) -> AnalyticsResponse:
    """Case figures use the case's added date; trends use the event's date.

    Operators get figures only for the cases and recordings they may see.
    """
    visible = visible_cases(user)
    in_range = [visible, *day_range(Case.created_at, date_from, date_to)]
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

    review_actions = session.execute(
        select(AuditEvent.action, AuditEvent.detail, User.display_name)
        .join(AuditEvent.case)
        .outerjoin(AuditEvent.actor)
        .where(
            AuditEvent.action.in_(REVIEW_ACTIONS),
            visible,
            *day_range(AuditEvent.created_at, date_from, date_to),
        )
    ).all()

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
            [visible, *day_range(Assessment.created_at, date_from, date_to)],
        ),
        reviews_completed_per_day=_per_day(
            session,
            Review.completed_at,
            [visible, *day_range(Review.completed_at, date_from, date_to)],
        ),
        review_actions_per_day=_per_day(
            session,
            AuditEvent.created_at,
            [
                visible,
                AuditEvent.action.in_(REVIEW_ACTIONS),
                *day_range(AuditEvent.created_at, date_from, date_to),
            ],
        ),
        review_actions_by_person=_ranked(
            Counter(name or BEFORE_ACCOUNTS for _, _, name in review_actions)
        ),
        # The detail of a correction event is "<indicator>: <decision>".
        corrections_by_decision=_ranked(
            Counter(
                detail.rpartition(": ")[2]
                for action, detail, _ in review_actions
                if action == "indicator_corrected"
            )
        ),
        audio=_audio_statistics(session, user, date_from, date_to),
    )


def get_dashboard(session: Session, user: User) -> DashboardResponse:
    analytics = get_analytics(session, user, None, None)
    query = select(AuditEvent).where(AuditEvent.action.not_in(ACCOUNT_ACTIONS))
    if user.role == OPERATOR:
        query = query.outerjoin(AuditEvent.case).where(
            or_(
                AuditEvent.actor_id == user.id,
                and_(AuditEvent.case_pk.is_not(None), visible_cases(user)),
            )
        )
    events = session.scalars(query.order_by(AuditEvent.id.desc()).limit(8))
    return DashboardResponse(
        total_cases=analytics.total_cases,
        awaiting_review=analytics.total_cases - analytics.reviewed_cases,
        reviewed=analytics.reviewed_cases,
        analyzed=analytics.analyzed_cases,
        pending=next(
            (item.count for item in analytics.cases_by_status if item.label == "pending"),
            0,
        ),
        cases_by_language=analytics.cases_by_language,
        indicators=analytics.indicators,
        recent_cases=recent_cases(session, user),
        recent_activity=[to_activity(event) for event in events],
    )
