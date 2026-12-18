import isolated_env  # noqa: F401  (must come first)
import unittest
from datetime import datetime

from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.app.database.connection import Base, _enable_sqlite_foreign_keys
from backend.app.models.case import Case


class CaseDatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        event.listen(self.engine, "connect", _enable_sqlite_foreign_keys)
        Base.metadata.create_all(bind=self.engine)

    def tearDown(self) -> None:
        self.engine.dispose()

    def test_synthetic_case_can_be_stored_and_read(self) -> None:
        with Session(self.engine) as session:
            session.add(
                Case(
                    case_id="SYN-TEST-001",
                    language="English",
                    text="Fictional example for testing.",
                    data_label="synthetic",
                )
            )
            session.commit()

            stored_case = session.scalar(
                select(Case).where(Case.case_id == "SYN-TEST-001")
            )

        self.assertIsNotNone(stored_case)
        assert stored_case is not None
        self.assertEqual(stored_case.data_label, "synthetic")
        self.assertIsInstance(stored_case.created_at, datetime)
        self.assertIsNone(stored_case.created_at.tzinfo)

    def test_database_rejects_non_synthetic_case_label(self) -> None:
        with Session(self.engine) as session:
            session.add(
                Case(
                    case_id="REAL-TEST-001",
                    language="English",
                    text="Must never be persisted.",
                    data_label="real",
                )
            )
            with self.assertRaises(IntegrityError):
                session.commit()

    def test_sqlite_foreign_key_enforcement_is_enabled(self) -> None:
        with self.engine.connect() as connection:
            pragma_value = connection.exec_driver_sql(
                "PRAGMA foreign_keys"
            ).scalar_one()

        self.assertEqual(pragma_value, 1)


if __name__ == "__main__":
    unittest.main()
