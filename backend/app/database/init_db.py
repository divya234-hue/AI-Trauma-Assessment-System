"""Upgrade the local SQLite schema and load the bundled synthetic cases."""

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from backend.app.api.dependencies import get_synthetic_cases
from backend.app.config import MIGRATIONS_PATH
from backend.app.database.connection import engine
from backend.app.models import Case, Review


def run_migrations(target: Engine) -> None:
    """Apply pending migrations; they only add tables and columns."""
    config = Config()
    config.set_main_option(
        "script_location", str(MIGRATIONS_PATH).replace("%", "%%")
    )
    with target.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")


def seed_synthetic_cases(session: Session) -> None:
    """Add missing bundled cases and review rows; existing rows are kept."""
    existing = set(session.scalars(select(Case.case_id)))
    for case in get_synthetic_cases().values():
        if case["case_id"] not in existing:
            session.add(
                Case(
                    case_id=case["case_id"],
                    language=case["language"],
                    text=case["text"],
                )
            )
    session.flush()

    unreviewed = select(Case.id).where(~Case.review.has())
    for case_pk in session.scalars(unreviewed).all():
        session.add(Review(case_pk=case_pk))
    session.commit()


def init_db(target: Engine = engine) -> None:
    run_migrations(target)
    with Session(target) as session:
        seed_synthetic_cases(session)


if __name__ == "__main__":
    init_db()
