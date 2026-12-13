"""Create the local SQLite tables for imported SQLAlchemy models."""

from backend.app.database.connection import Base, engine
from backend.app import models


def init_db() -> None:
    if models.Case.__tablename__ not in Base.metadata.tables:
        raise RuntimeError("Case model was not registered with SQLAlchemy")
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
