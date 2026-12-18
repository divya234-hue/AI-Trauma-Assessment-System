"""Alembic environment: uses the caller's connection or the app database."""

from alembic import context

from backend.app import models  # noqa: F401  (registers the tables)
from backend.app.database.connection import Base, engine


def _run(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


_connection = context.config.attributes.get("connection")
if _connection is not None:
    _run(_connection)
else:
    with engine.begin() as connection:
        _run(connection)
