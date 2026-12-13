"""SQLAlchemy model for fictional sample cases."""

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.connection import Base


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
    text: Mapped[str] = mapped_column(String)
    data_label: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="synthetic",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
    )
