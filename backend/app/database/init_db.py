"""Back up, upgrade and unlock the SQLite database, then load the samples."""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, inspect, select
from sqlalchemy.orm import Session

from backend.app.api.dependencies import get_synthetic_cases
from backend.app.config import BACKUP_DIR, MIGRATIONS_PATH, RETENTION_DAYS
from backend.app.database.backup import create_backup
from backend.app.database.connection import engine
from backend.app.database.encrypted_columns import verify_key
from backend.app.models import Case, Review
from backend.app.security.encryption import get_keyring
from backend.app.services.deletion_service import deleted_case_ids, purge_expired


logger = logging.getLogger(__name__)


def run_migrations(target: Engine, backup_dir: Path = BACKUP_DIR) -> None:
    """Apply pending migrations in one transaction, after a verified backup."""
    keyring = get_keyring()
    config = Config()
    config.set_main_option(
        "script_location", str(MIGRATIONS_PATH).replace("%", "%%")
    )
    head = ScriptDirectory.from_config(config).get_current_head()
    with target.connect() as connection:
        current = MigrationContext.configure(connection).get_current_revision()
        has_data = inspect(connection).has_table("cases")
    if current == head:
        return

    if has_data:
        path = create_backup(
            Path(target.url.database), keyring, "before-migration", backup_dir
        )
        logger.info("Backed up the database to %s before upgrading it", path.name)

    with target.begin() as connection:
        # Python's sqlite3 does not open a transaction for CREATE or ALTER, so
        # without this a failed upgrade would be left half applied.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")

    # Rewrite the file so that old, unencrypted pages do not stay in it.
    with target.connect().execution_options(
        isolation_level="AUTOCOMMIT"
    ) as connection:
        connection.exec_driver_sql("VACUUM")


def seed_synthetic_cases(session: Session) -> None:
    """Add bundled cases that are missing, except those deleted by the user."""
    known = set(session.scalars(select(Case.case_id))) | deleted_case_ids(session)
    for case in get_synthetic_cases().values():
        if case["case_id"] not in known:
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


def init_db(target: Engine = engine, backup_dir: Path = BACKUP_DIR) -> None:
    run_migrations(target, backup_dir)
    with target.connect() as connection:
        verify_key(connection, get_keyring())
    with Session(target) as session:
        seed_synthetic_cases(session)
        if RETENTION_DAYS:
            purge_expired(session, RETENTION_DAYS)


if __name__ == "__main__":
    init_db()
