"""SQLAlchemy models for fictional cases and their review trail."""

from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.connection import Base
from backend.app.security.encryption import EncryptedJSON, EncryptedText


def utc_now() -> datetime:
    """SQLite stores naive datetimes, so every stored timestamp is naive UTC."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Case(Base):
    __tablename__ = "cases"
    __table_args__ = (
        CheckConstraint(
            "data_label = 'synthetic'",
            name="ck_cases_synthetic_only",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    language: Mapped[str] = mapped_column(String(32))
    # Deferred so that listing or deleting cases never decrypts their text.
    text: Mapped[str] = mapped_column(EncryptedText("cases.text"), deferred=True)
    data_label: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="synthetic",
    )
    # "bundled" (sample dataset) or "user_created" (entered in the app).
    source: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="bundled",
        server_default="bundled",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        default=utc_now,
    )

    assessments: Mapped[list["Assessment"]] = relationship(
        back_populates="case", order_by="Assessment.id"
    )
    review: Mapped["Review"] = relationship(back_populates="case")
    audit_events: Mapped[list["AuditEvent"]] = relationship(
        back_populates="case", order_by="AuditEvent.id"
    )


class Assessment(Base):
    """One immutable rule-engine result for a case."""

    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(primary_key=True)
    case_pk: Mapped[int] = mapped_column(ForeignKey("cases.id"), index=True)
    engine_version: Mapped[str] = mapped_column(String(32))
    result: Mapped[dict] = mapped_column(EncryptedJSON("assessments.result"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now, index=True
    )

    case: Mapped[Case] = relationship(back_populates="assessments")


class Review(Base):
    """Human conclusions, kept apart from the AI output in Assessment."""

    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'in_review', 'further_review', 'reviewed')",
            name="ck_reviews_status",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    case_pk: Mapped[int] = mapped_column(ForeignKey("cases.id"), unique=True)
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    conclusion: Mapped[str] = mapped_column(
        EncryptedText("reviews.conclusion"), default=""
    )
    support_pathways: Mapped[list] = mapped_column(
        EncryptedJSON("reviews.support_pathways"), default=list
    )
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, index=True)

    case: Mapped[Case] = relationship(back_populates="review")
    notes: Mapped[list["ReviewNote"]] = relationship(order_by="ReviewNote.id")
    corrections: Mapped[list["IndicatorCorrection"]] = relationship(
        order_by="IndicatorCorrection.indicator"
    )


class ReviewNote(Base):
    __tablename__ = "review_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    review_id: Mapped[int] = mapped_column(ForeignKey("reviews.id"), index=True)
    text: Mapped[str] = mapped_column(EncryptedText("review_notes.text"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class IndicatorCorrection(Base):
    """A reviewer's decision about one indicator; the AI result is untouched."""

    __tablename__ = "indicator_corrections"
    __table_args__ = (
        UniqueConstraint("review_id", "indicator", name="uq_correction_indicator"),
        CheckConstraint(
            "decision IN ('confirmed', 'rejected', 'added')",
            name="ck_corrections_decision",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    review_id: Mapped[int] = mapped_column(ForeignKey("reviews.id"))
    indicator: Mapped[str] = mapped_column(String(32))
    decision: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str] = mapped_column(
        EncryptedText("indicator_corrections.reason"), default=""
    )
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class Transcription(Base):
    """Saved only when the operator asks for it; audio is never stored."""

    __tablename__ = "transcriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(16))
    language: Mapped[str] = mapped_column(String(16))
    model_size: Mapped[str] = mapped_column(String(16))
    machine_text: Mapped[str] = mapped_column(
        EncryptedText("transcriptions.machine_text")
    )
    corrected_text: Mapped[str | None] = mapped_column(
        EncryptedText("transcriptions.corrected_text")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime)


class EncryptionState(Base):
    """One encrypted known value that shows whether the key fits."""

    __tablename__ = "encryption_state"

    id: Mapped[int] = mapped_column(primary_key=True)
    key_check: Mapped[str] = mapped_column(String)


class AuditEvent(Base):
    """Activity log. Never put case text or notes in `detail`."""

    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    case_pk: Mapped[int | None] = mapped_column(ForeignKey("cases.id"), index=True)
    action: Mapped[str] = mapped_column(String(32))
    detail: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now, index=True
    )

    case: Mapped[Case | None] = relationship(back_populates="audit_events")
