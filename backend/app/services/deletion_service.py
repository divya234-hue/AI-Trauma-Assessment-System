"""Permanent deletion of cases and transcripts, and the retention limit.

Each deletion is one transaction. It leaves a receipt in the activity log with
the record's ID and time, never its content. See docs/security-and-privacy.md.
"""

from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from backend.app.models import (
    Assessment,
    AuditEvent,
    Case,
    IndicatorCorrection,
    Review,
    ReviewNote,
    Transcription,
    User,
)
from backend.app.models.case import utc_now
from backend.app.schemas.workspace import (
    CaseDeletionResult,
    TranscriptionDeletionResult,
)
from backend.app.services.audit_service import record_event
from backend.app.services.case_service import get_case, may_delete
from backend.app.services.transcription_service import (
    TranscriptionNotFoundError,
    require_own_transcription,
)


CASE_DELETED = "case_deleted"


def deleted_case_ids(session: Session) -> set[str]:
    """IDs that must not be reused or loaded again from the bundled samples."""
    return set(
        session.scalars(
            select(AuditEvent.detail).where(AuditEvent.action == CASE_DELETED)
        )
    )


def _remove_case(session: Session, case: Case) -> CaseDeletionResult:
    """Delete a case and everything that refers to it, without committing."""
    review_ids = select(Review.id).where(Review.case_pk == case.id)
    removed = {}
    # Children first: foreign keys are enforced.
    for name, model, condition in (
        ("notes", ReviewNote, ReviewNote.review_id.in_(review_ids)),
        (
            "corrections",
            IndicatorCorrection,
            IndicatorCorrection.review_id.in_(review_ids),
        ),
        ("reviews", Review, Review.case_pk == case.id),
        ("analyses", Assessment, Assessment.case_pk == case.id),
        ("history_entries", AuditEvent, AuditEvent.case_pk == case.id),
        ("cases", Case, Case.id == case.id),
    ):
        removed[name] = session.execute(
            delete(model)
            .where(condition)
            .execution_options(synchronize_session=False)
        ).rowcount
    record_event(session, CASE_DELETED, case.case_id)
    return CaseDeletionResult(case_id=case.case_id, removed=removed)


class DeletionNotAllowedError(PermissionError):
    """The signed-in person may see this case but not delete it."""


def delete_case(session: Session, case_id: str, user: User) -> CaseDeletionResult:
    case = get_case(session, case_id)
    if not may_delete(case, user):
        raise DeletionNotAllowedError
    result = _remove_case(session, case)
    session.commit()
    return result


def _remove_transcription(session: Session, transcription_id: int) -> None:
    # Deletes by ID, so a transcript that cannot be decrypted can still go.
    removed = session.execute(
        delete(Transcription)
        .where(Transcription.id == transcription_id)
        .execution_options(synchronize_session=False)
    ).rowcount
    if not removed:
        raise TranscriptionNotFoundError(transcription_id)
    record_event(
        session, "transcription_deleted", f"transcript {transcription_id}"
    )


def delete_transcription(
    session: Session, transcription_id: int, user: User
) -> TranscriptionDeletionResult:
    require_own_transcription(session, transcription_id, user)
    _remove_transcription(session, transcription_id)
    session.commit()
    return TranscriptionDeletionResult(id=transcription_id)


def purge_expired(session: Session, days: int) -> tuple[int, int]:
    """Delete user records with no change for `days`; keep bundled samples."""
    cutoff = utc_now() - timedelta(days=days)
    cases = session.scalars(
        select(Case)
        .join(Case.review)
        .where(Case.source == "user_created", Review.updated_at < cutoff)
    ).all()
    transcriptions = session.scalars(
        select(Transcription.id).where(
            func.coalesce(Transcription.corrected_at, Transcription.created_at)
            < cutoff
        )
    ).all()
    for case in cases:
        _remove_case(session, case)
    for transcription_id in transcriptions:
        _remove_transcription(session, transcription_id)
    session.commit()
    return len(cases), len(transcriptions)
