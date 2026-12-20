"""Encryption, migration, backup, key and deletion behaviour."""

import isolated_env  # noqa: F401  (must come first)
import logging
import os
import sqlite3
import subprocess
import sys
import unittest
from contextlib import closing
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from alembic import command
from accounts import sign_in_administrator
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select, text, update
from sqlalchemy.orm import Session

from backend.app.config import MIGRATIONS_PATH, PROJECT_ROOT, _read_days
from backend.app.database import backup
from backend.app.database.connection import (
    Base,
    _enable_sqlite_foreign_keys,
    get_db,
)
from backend.app.database.encrypted_columns import (
    ENCRYPTED_COLUMNS,
    encrypt_columns,
    verify_columns,
)
from backend.app.database.init_db import init_db
from backend.app.main import app
from backend.app.models import (
    Assessment,
    AuditEvent,
    Case,
    Review,
    ReviewNote,
    Transcription,
)
from backend.app.models.case import utc_now
from backend.app.security import encryption
from backend.app.security.encryption import (
    DecryptionError,
    Keyring,
    KeyConfigurationError,
    generate_key,
    get_keyring,
)
from backend.app.services.deletion_service import purge_expired


API = "/api/v1"
SECRET = "fictional marker sentence about a lighthouse"


def new_keyring(*previous: bytes) -> tuple[bytes, Keyring]:
    key = os.urandom(32)
    return key, Keyring(key, list(previous))


class EncryptionTests(unittest.TestCase):
    def test_round_trip_hides_the_text_and_never_repeats(self) -> None:
        _, keyring = new_keyring()
        message = "मुझे डर लग रहा है, this is fictional"
        first = keyring.encrypt_text(message, "cases.text")
        self.assertNotIn("fictional", first)
        self.assertNotEqual(first, keyring.encrypt_text(message, "cases.text"))
        self.assertEqual(keyring.decrypt_text(first, "cases.text"), message)

    def test_altered_moved_foreign_and_plain_values_are_refused(self) -> None:
        _, keyring = new_keyring()
        _, stranger = new_keyring()
        token = keyring.encrypt_text("fictional", "cases.text")
        middle = len(token) // 2
        altered = (
            token[:middle]
            + ("A" if token[middle] != "A" else "B")
            + token[middle + 1 :]
        )
        for name, ring, value, context in (
            ("altered", keyring, altered, "cases.text"),
            ("truncated", keyring, token[:20], "cases.text"),
            ("other column", keyring, token, "review_notes.text"),
            ("other key", stranger, token, "cases.text"),
            ("plaintext", keyring, "fictional", "cases.text"),
        ):
            with self.subTest(name), self.assertRaises(DecryptionError):
                ring.decrypt_text(value, context)

    def test_missing_and_invalid_keys_fail_without_showing_the_value(self) -> None:
        self.addCleanup(get_keyring.cache_clear)
        for value in ("", "   ", "too-short", "!" * 44, "A" * 40):
            get_keyring.cache_clear()
            with (
                self.subTest(value=value),
                patch.dict(os.environ, {encryption.KEY_VARIABLE: value}),
                self.assertRaises(KeyConfigurationError) as caught,
            ):
                get_keyring()
            if value.strip():
                self.assertNotIn(value, str(caught.exception))

    def test_previous_keys_still_open_old_data(self) -> None:
        old_key, old = new_keyring()
        _, current = new_keyring(old_key)
        token = old.encrypt_text("fictional", "cases.text")
        self.assertEqual(current.decrypt_text(token, "cases.text"), "fictional")


class FileDatabaseTestCase(unittest.TestCase):
    def setUp(self) -> None:
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "test.sqlite3"
        self.backups = Path(directory.name) / "backups"
        self.engine = create_engine(
            f"sqlite:///{self.path}", connect_args={"check_same_thread": False}
        )
        self.addCleanup(self.engine.dispose)
        event.listen(self.engine, "connect", _enable_sqlite_foreign_keys)

    def start(self) -> None:
        init_db(self.engine, self.backups)

    def rows(self, query: str) -> list[tuple]:
        with closing(sqlite3.connect(self.path)) as connection:
            return connection.execute(query).fetchall()

    def create_unencrypted_database(self) -> None:
        """Build a database as the previous version left it, with plain text."""
        config = Config()
        config.set_main_option("script_location", str(MIGRATIONS_PATH))
        with self.engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "0001")
            for statement in (
                "INSERT INTO cases VALUES (1, 'SYN-USR-0001', 'English', "
                f"'{SECRET}', 'synthetic', 'user_created', '2026-01-01')",
                "INSERT INTO assessments VALUES (1, 1, '1.0.0', "
                f"'{{\"indicators\": {{\"fear\": [\"{SECRET}\"]}}}}', '2026-01-01')",
                "INSERT INTO reviews VALUES (1, 1, 'reviewed', "
                f"'{SECRET}', '[\"legal\"]', '2026-01-01', '2026-01-01')",
                f"INSERT INTO review_notes VALUES (1, 1, '{SECRET}', '2026-01-01')",
                "INSERT INTO indicator_corrections VALUES "
                f"(1, 1, 'fear', 'rejected', '{SECRET}', '2026-01-01')",
                "INSERT INTO transcriptions VALUES (1, 'upload', 'en', 'small', "
                f"'{SECRET}', NULL, '2026-01-01', NULL)",
                "INSERT INTO audit_events VALUES "
                "(1, 1, 'case_created', '', '2026-01-01')",
            ):
                connection.execute(text(statement))


class MigrationTests(FileDatabaseTestCase):
    def test_existing_records_are_backed_up_encrypted_and_unchanged(self) -> None:
        self.create_unencrypted_database()
        self.assertIn(SECRET.encode(), self.path.read_bytes())
        self.start()

        content = self.path.read_bytes()
        self.assertNotIn(SECRET.encode(), content)
        self.assertNotIn(b"following me on my way home", content)
        with self.engine.connect() as connection:
            self.assertGreater(verify_columns(connection, get_keyring()), 0)
        with Session(self.engine) as session:
            case = session.scalar(select(Case).where(Case.case_id == "SYN-USR-0001"))
            self.assertEqual(case.text, SECRET)
            self.assertEqual(
                case.assessments[0].result, {"indicators": {"fear": [SECRET]}}
            )
            self.assertEqual(case.review.conclusion, SECRET)
            self.assertEqual(case.review.support_pathways, ["legal"])
            self.assertEqual(case.review.notes[0].text, SECRET)
            self.assertEqual(case.review.corrections[0].reason, SECRET)
            transcript = session.get(Transcription, 1)
            self.assertEqual(
                (transcript.machine_text, transcript.corrected_text), (SECRET, None)
            )

        (saved,) = backup.list_backups(self.backups)
        self.assertIn("before-migration", saved.name)
        self.assertNotIn(SECRET.encode(), saved.read_bytes())
        self.assertIn(SECRET.encode(), backup.read_backup(saved, get_keyring()))

        self.start()
        self.assertEqual(backup.list_backups(self.backups), [saved])

    def test_failed_migration_leaves_the_original_database(self) -> None:
        self.create_unencrypted_database()
        before = self.rows("SELECT * FROM cases")
        with (
            patch(
                "backend.app.database.encrypted_columns.is_encrypted",
                side_effect=[False, False, False, RuntimeError("stopped")],
            ),
            self.assertRaises(RuntimeError),
        ):
            self.start()
        self.assertEqual(self.rows("SELECT * FROM cases"), before)
        self.assertEqual(self.rows("SELECT * FROM alembic_version"), [("0001",)])
        self.start()
        self.assertEqual(self.rows("SELECT * FROM alembic_version"), [("0003",)])

    def test_backup_can_undo_the_migration(self) -> None:
        self.create_unencrypted_database()
        before = {
            table: self.rows(f"SELECT * FROM {table}")
            for table in ("cases", "assessments", "reviews", "review_notes")
        }
        self.start()
        (saved,) = backup.list_backups(self.backups)
        self.engine.dispose()
        backup.restore_backup(saved, self.path, get_keyring(), self.backups)
        for table, rows in before.items():
            self.assertEqual(self.rows(f"SELECT * FROM {table}"), rows)

    def test_missing_key_stops_before_anything_changes(self) -> None:
        self.create_unencrypted_database()
        before = self.path.read_bytes()
        self.addCleanup(get_keyring.cache_clear)
        get_keyring.cache_clear()
        with (
            patch.dict(os.environ, {encryption.KEY_VARIABLE: ""}),
            self.assertRaisesRegex(KeyConfigurationError, "is not set"),
        ):
            self.start()
        self.assertEqual(self.path.read_bytes(), before)

    def test_wrong_key_is_refused_before_anything_is_written(self) -> None:
        self.start()
        before = self.path.read_bytes()
        self.addCleanup(get_keyring.cache_clear)
        get_keyring.cache_clear()
        with (
            patch.dict(os.environ, {encryption.KEY_VARIABLE: generate_key()}),
            self.assertRaisesRegex(KeyConfigurationError, "does not open"),
        ):
            self.start()
        self.assertEqual(self.path.read_bytes(), before)

    def test_every_free_text_column_is_encrypted(self) -> None:
        encrypted = {f"{table}.{column}" for table, column, _ in ENCRYPTED_COLUMNS}
        declared = {
            str(column)
            for table in Base.metadata.sorted_tables
            for column in table.columns
            if isinstance(
                column.type, (encryption.EncryptedText, encryption.EncryptedJSON)
            )
        }
        self.assertEqual(encrypted, declared)

    def test_rotation_moves_every_value_to_the_new_key(self) -> None:
        self.create_unencrypted_database()
        self.start()
        old_key = encryption._decode_key(
            os.environ[encryption.KEY_VARIABLE], encryption.KEY_VARIABLE
        )
        new_key, both = new_keyring(old_key)
        with self.engine.begin() as connection:
            changed = encrypt_columns(connection, both)
        with self.engine.connect() as connection:
            self.assertEqual(verify_columns(connection, Keyring(new_key)), changed)


class BackupTests(FileDatabaseTestCase):
    def test_backup_and_restore_return_the_same_records(self) -> None:
        self.start()
        before = self.rows("SELECT * FROM cases ORDER BY id")
        saved = backup.create_backup(self.path, get_keyring(), "test", self.backups)
        with self.engine.begin() as connection:
            connection.execute(text("DELETE FROM reviews"))
            connection.execute(text("DELETE FROM cases"))
        self.engine.dispose()

        safety_copy = backup.restore_backup(
            saved, self.path, get_keyring(), self.backups
        )
        self.assertEqual(self.rows("SELECT * FROM cases ORDER BY id"), before)
        self.assertIn("before-restore", safety_copy.name)
        self.start()

    def test_damaged_foreign_and_wrong_key_backups_change_nothing(self) -> None:
        self.start()
        saved = backup.create_backup(self.path, get_keyring(), "test", self.backups)
        self.engine.dispose()
        before = self.path.read_bytes()
        damaged = self.backups / "damaged"
        content = bytearray(saved.read_bytes())
        content[-1] ^= 1
        damaged.write_bytes(content)
        foreign = self.backups / "foreign"
        foreign.write_bytes(b"not a backup")
        for path, keyring in (
            (damaged, get_keyring()),
            (foreign, get_keyring()),
            (saved, new_keyring()[1]),
            (self.backups / "missing", get_keyring()),
        ):
            with self.subTest(path.name), self.assertRaises(backup.BackupError):
                backup.restore_backup(path, self.path, keyring, self.backups)
        self.assertEqual(self.path.read_bytes(), before)


class CommandLineTests(unittest.TestCase):
    """Runs the real script against a temporary copy of the project settings."""

    def setUp(self) -> None:
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.env_file = Path(directory.name) / ".env"
        self.database = Path(directory.name) / "app.sqlite3"

    def run_script(self, *arguments: str) -> subprocess.CompletedProcess:
        code = (
            "import sys, dotenv; from pathlib import Path; "
            f"env = Path({str(self.env_file)!r}); dotenv.load_dotenv(env); "
            "import backend.app.config as config; config.ENV_FILE = env; "
            "sys.path.insert(0, 'scripts'); import manage_database; "
            f"sys.argv = ['manage_database.py', *{list(arguments)!r}]; "
            "from backend.app.database.init_db import init_db; "
            f"{'init_db()' if arguments[0] != 'generate-key' else 'pass'}; "
            "raise SystemExit(manage_database.main())"
        )
        environment = {
            name: value
            for name, value in os.environ.items()
            if not name.startswith("SAHAARA_")
        }
        environment["SAHAARA_DATABASE_PATH"] = str(self.database)
        # Stops the project's own .env from being used instead.
        if not self.env_file.exists():
            environment[encryption.KEY_VARIABLE] = ""
            environment[encryption.PREVIOUS_KEYS_VARIABLE] = ""
        else:
            for line in self.env_file.read_text().splitlines():
                name, _, value = line.partition("=")
                environment[name] = value
        environment["SAHAARA_RETENTION_DAYS"] = "0"
        return subprocess.run(
            [sys.executable, "-c", code],
            cwd=PROJECT_ROOT,
            env=environment,
            capture_output=True,
            text=True,
        )

    def test_key_rotation_backup_and_restore_from_the_command_line(self) -> None:
        created = self.run_script("generate-key")
        self.assertEqual(created.returncode, 0, created.stderr)
        key = self.env_file.read_text().split("=", 1)[1].strip()
        self.assertNotIn(key, created.stdout + created.stderr)
        self.assertEqual(self.run_script("generate-key").returncode, 1)

        self.assertEqual(self.run_script("backup").returncode, 0)
        rotated = self.run_script("rotate-key")
        self.assertEqual(rotated.returncode, 0, rotated.stderr)
        self.assertNotIn(f"{encryption.KEY_VARIABLE}={key}", self.env_file.read_text())
        status = self.run_script("status")
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertIn("Backups: 2", status.stdout)

        name = sorted((self.database.parent / "backups").iterdir())[0].name
        self.assertEqual(self.run_script("restore", name).returncode, 1)
        restored = self.run_script("restore", name, "--yes")
        self.assertEqual(restored.returncode, 0, restored.stderr)
        self.assertEqual(self.run_script("status").returncode, 0)


class APITestCase(FileDatabaseTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.start()

        def use_test_database():
            with Session(self.engine, autoflush=False, expire_on_commit=False) as db:
                yield db

        app.dependency_overrides[get_db] = use_test_database
        self.addCleanup(app.dependency_overrides.clear)
        self.client = TestClient(
            app, base_url="http://localhost", raise_server_exceptions=False
        )
        sign_in_administrator(self.client)


class DeletionTests(APITestCase):
    def create_reviewed_case(self) -> str:
        created = self.client.post(
            f"{API}/cases",
            json={"confirm_synthetic": True, "language": "English", "text": SECRET},
        )
        path = f"{API}/cases/{created.json()['case_id']}"
        self.client.post(f"{path}/assessments")
        self.client.patch(f"{path}/review", json={"status": "in_review"})
        self.client.put(
            f"{path}/review/corrections/fear",
            json={"decision": "added", "reason": SECRET},
        )
        self.client.post(f"{path}/review/notes", json={"text": SECRET})
        saved = self.client.patch(f"{path}/review", json={"conclusion": SECRET})
        self.assertEqual(saved.status_code, 200, saved.text)
        return path

    def totals(self) -> dict[str, int]:
        with closing(sqlite3.connect(self.path)) as connection:
            return backup.count_rows(connection)

    def test_deleting_a_case_removes_every_linked_record(self) -> None:
        before = self.totals()
        path = self.create_reviewed_case()
        response = self.client.delete(path)

        self.assertEqual(response.status_code, 200)
        removed = response.json()["removed"]
        self.assertEqual(
            {name: removed[name] for name in removed if name != "history_entries"},
            {"notes": 1, "corrections": 1, "reviews": 1, "analyses": 1, "cases": 1},
        )
        self.assertEqual(
            self.totals(), {**before, "audit_events": before["audit_events"] + 1}
        )
        with Session(self.engine) as session:
            receipt = session.scalar(
                select(AuditEvent).where(AuditEvent.action == "case_deleted")
            )
            self.assertEqual(
                (receipt.case_pk, receipt.detail),
                (None, response.json()["case_id"]),
            )
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.delete(path).status_code, 404)
        activity = self.client.get(f"{API}/dashboard").json()["recent_activity"]
        self.assertEqual(activity[0]["action"], "case_deleted")

    def test_deleted_ids_are_not_reused_and_samples_stay_deleted(self) -> None:
        first = self.create_reviewed_case()
        self.client.delete(first)
        self.assertNotEqual(self.create_reviewed_case(), first)

        sample = f"{API}/cases/SYN-EN-001"
        self.assertEqual(self.client.delete(sample).status_code, 200)
        self.start()
        self.assertEqual(self.client.get(sample).status_code, 404)

    def test_failed_deletion_keeps_the_whole_case(self) -> None:
        path = self.create_reviewed_case()
        before = self.totals()
        with self.engine.begin() as connection:
            connection.execute(text(
                "CREATE TRIGGER keep BEFORE DELETE ON cases "
                "BEGIN SELECT RAISE(ABORT, 'blocked'); END"
            ))
        response = self.client.delete(path)
        self.assertEqual(response.status_code, 500)
        self.assertEqual(self.totals(), before)
        self.assertEqual(self.client.get(path).json()["text"], SECRET)

    def test_invalid_and_cross_site_deletions_are_refused(self) -> None:
        sample = f"{API}/cases/SYN-EN-001"
        self.assertEqual(
            self.client.delete(sample, headers={"Origin": "https://evil.example"})
            .status_code,
            403,
        )
        self.assertEqual(self.client.get(sample).status_code, 200)
        self.assertEqual(self.client.delete(f"{API}/cases").status_code, 405)
        self.assertEqual(self.client.delete(f"{API}/cases/' OR 1=1").status_code, 404)
        self.assertEqual(self.client.delete(f"{API}/transcriptions/99").status_code, 404)
        self.assertEqual(self.client.delete(f"{API}/transcriptions/x").status_code, 422)
        preflight = self.client.options(
            sample,
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "DELETE",
            },
        )
        self.assertEqual(preflight.status_code, 200)

    def test_deleting_needs_a_signed_in_administrator(self) -> None:
        """Operators and reviewers are covered in test_accounts."""
        sample = f"{API}/cases/SYN-EN-002"
        stranger = TestClient(app, base_url="http://localhost")
        self.assertEqual(stranger.delete(sample).status_code, 401)
        self.assertEqual(self.client.delete(sample).status_code, 200)

    def test_version_1_analysis_results_still_open(self) -> None:
        """Results saved by the first engine lack positions and statuses."""
        self.client.post(f"{API}/cases/SYN-EN-001/assessments")
        with Session(self.engine) as session:
            saved = session.scalar(select(Assessment))
            old = {**saved.result, "engine_version": "1.0.0"}
            old["evidence"] = [
                {
                    key: item[key]
                    for key in ("indicator", "phrase", "sentence", "possibly_negated")
                }
                for item in old["evidence"]
            ]
            saved.result = old
            session.commit()
        response = self.client.get(f"{API}/cases/SYN-EN-001")
        self.assertEqual(response.status_code, 200)
        result = response.json()["latest_assessment"]["result"]
        self.assertEqual(result["engine_version"], "1.0.0")
        self.assertNotIn("status", result["evidence"][0])

    def test_transcript_is_deleted_with_its_correction(self) -> None:
        with Session(self.engine) as session:
            session.add(
                Transcription(
                    source="upload",
                    language="en",
                    model_size="small",
                    machine_text=SECRET,
                    corrected_text=SECRET,
                )
            )
            session.commit()
        response = self.client.delete(f"{API}/transcriptions/1")
        self.assertEqual((response.status_code, response.json()), (200, {"id": 1}))
        self.assertEqual(self.client.get(f"{API}/transcriptions").json(), [])

    def test_damaged_case_is_reported_and_can_still_be_deleted(self) -> None:
        with self.engine.begin() as connection:
            connection.execute(text(
                "UPDATE cases SET text = 'edited by hand' WHERE case_id = 'SYN-EN-001'"
            ))
        path = f"{API}/cases/SYN-EN-001"
        response = self.client.get(path)
        self.assertEqual(response.status_code, 500)
        self.assertIn("could not be decrypted", response.json()["detail"])
        self.assertNotIn("edited by hand", response.text)
        self.assertEqual(self.client.get(f"{API}/cases").status_code, 200)
        self.assertEqual(self.client.delete(path).status_code, 200)

    def test_retention_deletes_only_old_user_records(self) -> None:
        old = self.create_reviewed_case()
        recent = self.create_reviewed_case()
        with Session(self.engine) as session:
            session.add(
                Transcription(
                    source="upload", language="en", model_size="small",
                    machine_text=SECRET, created_at=utc_now() - timedelta(days=40),
                )
            )
            long_ago = utc_now() - timedelta(days=40)
            session.execute(update(Review).values(updated_at=long_ago))
            session.execute(
                update(Review)
                .where(Review.case.has(Case.case_id == recent.rsplit("/", 1)[1]))
                .values(updated_at=utc_now())
            )
            session.commit()
            self.assertEqual(purge_expired(session, 30), (1, 1))
            self.assertEqual(session.scalar(select(func.count(Case.id))), 13)
            self.assertEqual(session.scalar(select(func.count(ReviewNote.id))), 1)
        self.assertEqual(self.client.get(old).status_code, 404)
        self.assertEqual(self.client.get(recent).status_code, 200)

    def test_running_an_analysis_restarts_the_retention_period(self) -> None:
        path = self.create_reviewed_case()
        with Session(self.engine) as session:
            session.execute(
                update(Review).values(updated_at=utc_now() - timedelta(days=40))
            )
            session.commit()
        self.assertEqual(self.client.post(f"{path}/assessments").status_code, 201)
        with Session(self.engine) as session:
            self.assertEqual(purge_expired(session, 30), (0, 0))

    def test_retention_setting_is_validated(self) -> None:
        for value, expected in (("", 0), ("0", 0), ("30", 30)):
            with patch.dict(os.environ, {"DAYS": value}):
                self.assertEqual(_read_days("DAYS"), expected)
        for value in ("-1", "soon", "1.5", "99999999999"):
            with patch.dict(os.environ, {"DAYS": value}):
                with self.subTest(value), self.assertRaises(ValueError):
                    _read_days("DAYS")


class LeakTests(APITestCase):
    def test_database_errors_do_not_log_submitted_text(self) -> None:
        # The application engine hides parameters; check that setting as well.
        from backend.app.database.connection import engine

        self.assertTrue(engine.hide_parameters)
        with self.engine.begin() as connection:
            connection.execute(text(
                "CREATE TRIGGER full_disk BEFORE INSERT ON cases "
                "BEGIN SELECT RAISE(ABORT, 'blocked'); END"
            ))
        with self.assertLogs(level=logging.DEBUG) as logs:
            response = self.client.post(
                f"{API}/cases",
                json={"confirm_synthetic": True, "language": "English", "text": SECRET},
            )
        self.assertEqual(response.status_code, 500)
        self.assertIn("IntegrityError", "\n".join(logs.output))
        self.assertNotIn(SECRET, "\n".join(logs.output) + response.text)

    def test_body_without_a_declared_size_is_refused(self) -> None:
        response = self.client.post(
            f"{API}/analysis/text",
            content=iter([b"a" * 1024]),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(response.status_code, 411)


if __name__ == "__main__":
    unittest.main()
