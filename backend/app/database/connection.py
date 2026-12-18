"""SQLite engine, SQLAlchemy base, and request-scoped sessions."""

from collections.abc import Iterator
import sqlite3

from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry

from backend.app.config import DATABASE_PATH


DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    URL.create("sqlite", database=str(DATABASE_PATH)),
    connect_args={"check_same_thread": False},
    # Otherwise a database error would carry case text into the log.
    hide_parameters=True,
)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(
    connection: sqlite3.Connection,
    connection_record: ConnectionPoolEntry,
) -> None:
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    # Overwrite deleted rows instead of only marking their space as free.
    cursor.execute("PRAGMA secure_delete=ON")
    cursor.close()
    connection_record.info["sqlite_foreign_keys_enabled"] = True


class Base(DeclarativeBase):
    pass


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
