"""The activity log. Never put case text, notes or passwords in `detail`."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models import AuditEvent, Case
from backend.app.schemas.workspace import ActivityItem, ActivityPage


# Kept out of the dashboard, which is about cases; administrators see them in
# the full log.
ACCOUNT_ACTIONS = (
    "user_created",
    "user_updated",
    "password_changed",
    "signed_in",
    "sign_in_failed",
)


def record_event(
    session: Session, action: str, detail: str = "", case: Case | None = None
) -> None:
    """Add an event for the signed-in user, or for the system when there is none."""
    session.add(
        AuditEvent(
            case=case,
            action=action,
            detail=detail,
            actor_id=session.info.get("actor_id"),
        )
    )


def to_activity(event: AuditEvent) -> ActivityItem:
    return ActivityItem(
        id=event.id,
        case_id=event.case.case_id if event.case else None,
        action=event.action,
        detail=event.detail,
        actor=event.actor.display_name if event.actor else None,
        created_at=event.created_at,
    )


def list_events(session: Session, page: int, page_size: int) -> ActivityPage:
    events = session.scalars(
        select(AuditEvent)
        .order_by(AuditEvent.id.desc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    return ActivityPage(
        items=[to_activity(event) for event in events],
        total=session.scalar(select(func.count(AuditEvent.id))) or 0,
        page=page,
        page_size=page_size,
    )
