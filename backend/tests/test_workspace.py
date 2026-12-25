import isolated_env  # noqa: F401  (must come first)
import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from accounts import sign_in_administrator
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, inspect, select, text
from sqlalchemy.orm import Session

from ai_engine.speech.speech_to_text import SYNTHETIC_AUDIO_DIR
from backend.app.database.connection import (
    Base,
    _enable_sqlite_foreign_keys,
    get_db,
)
from backend.app.database.init_db import init_db
from backend.app.main import app
from backend.app.models import Assessment, AuditEvent, Case, Transcription


API = "/api/v1"
FAKE_TRANSCRIPT = {
    "status": "completed",
    "text": "Synthetic example",
    "language": "en",
    "language_probability": 0.9,
    "segments": [
        {
            "start": 0.0,
            "end": 1.0,
            "text": "Synthetic example",
            "average_log_probability": -0.2,
            "no_speech_probability": 0.01,
            "compression_ratio": 1.1,
        }
    ],
    "model_size": "small",
    "data_label": "synthetic",
    "human_review_required": True,
    "operator_correction_required": True,
    "notice": "Review this transcription.",
}
TRANSCRIBE = "backend.app.services.transcription_service.transcribe_samples"


class DatabaseTestCase(unittest.TestCase):
    """Each test gets its own temporary database, never the app's own file."""

    def setUp(self) -> None:
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.engine = create_engine(
            f"sqlite:///{Path(directory.name) / 'test.sqlite3'}",
            connect_args={"check_same_thread": False},
        )
        self.addCleanup(self.engine.dispose)
        event.listen(self.engine, "connect", _enable_sqlite_foreign_keys)


class MigrationTests(DatabaseTestCase):
    def test_migrated_schema_matches_the_models(self) -> None:
        init_db(self.engine)
        inspector = inspect(self.engine)
        for table in Base.metadata.sorted_tables:
            with self.subTest(table=table.name):
                self.assertEqual(
                    {
                        (column["name"], column["nullable"])
                        for column in inspector.get_columns(table.name)
                    },
                    {(column.name, column.nullable) for column in table.columns},
                )
                self.assertEqual(
                    {index["name"] for index in inspector.get_indexes(table.name)},
                    {index.name for index in table.indexes},
                )

    def test_existing_database_rows_are_preserved(self) -> None:
        with self.engine.begin() as connection:
            connection.execute(text(
                "CREATE TABLE cases (id INTEGER PRIMARY KEY, "
                "case_id VARCHAR(32) NOT NULL, language VARCHAR(32) NOT NULL, "
                "text VARCHAR NOT NULL, data_label VARCHAR(16) NOT NULL, "
                "created_at DATETIME NOT NULL)"
            ))
            connection.execute(text(
                "INSERT INTO cases VALUES (1, 'SYN-OLD', 'English', 'kept', "
                "'synthetic', '2025-01-01 00:00:00')"
            ))

        init_db(self.engine)
        init_db(self.engine)

        with Session(self.engine) as session:
            old = session.scalar(select(Case).where(Case.case_id == "SYN-OLD"))
            self.assertEqual((old.text, old.review.status), ("kept", "pending"))
            self.assertEqual(len(session.scalars(select(Case)).all()), 13)


class WorkspaceTestCase(DatabaseTestCase):
    """The API on a temporary database, signed in as an administrator."""

    def setUp(self) -> None:
        super().setUp()
        init_db(self.engine)

        def override():
            with Session(self.engine, expire_on_commit=False) as session:
                yield session

        app.dependency_overrides[get_db] = override
        self.addCleanup(app.dependency_overrides.clear)
        self.client = TestClient(app, base_url="http://localhost")
        sign_in_administrator(self.client)

    def call(self, method: str, path: str, expected: int = 200, **kwargs):
        response = self.client.request(method, API + path, **kwargs)
        self.assertEqual(response.status_code, expected, response.text)
        return response.json()

    def patch_review(self, expected: int = 200, case="SYN-EN-001", **body):
        return self.call("PATCH", f"/cases/{case}/review", expected, json=body)

    def rows(self, model) -> list:
        with Session(self.engine) as session:
            return list(session.scalars(select(model)))


class WorkspaceAPITests(WorkspaceTestCase):
    # Cases

    def test_case_list_filters_sorts_and_paginates(self) -> None:
        page = self.call("GET", "/cases?page_size=5&page=3")
        self.assertEqual((page["total"], len(page["items"])), (12, 2))
        self.assertNotIn("text", page["items"][0])

        self.assertEqual(self.call("GET", "/cases?language=Hindi")["total"], 4)
        self.assertEqual(self.call("GET", "/cases?search=en-001")["total"], 2)
        self.assertEqual(self.call("GET", "/cases?search=%25")["total"], 0)
        self.assertEqual(self.call("GET", "/cases?status=reviewed")["total"], 0)
        ids = [
            item["case_id"]
            for item in self.call("GET", "/cases?order=desc&page_size=50")["items"]
        ]
        self.assertEqual(ids, sorted(ids, reverse=True))

    def test_case_list_filters_by_date(self) -> None:
        created = self.call("GET", "/cases")["items"][0]["created_at"]
        self.assertTrue(created.endswith("Z"))
        day = date.fromisoformat(created[:10])
        before = day - timedelta(days=1)
        same_day = f"/cases?date_from={day}&date_to={day}"
        self.assertEqual(self.call("GET", same_day)["total"], 12)
        self.assertEqual(self.call("GET", f"/cases?date_to={before}")["total"], 0)
        self.assertEqual(self.call("GET", "/cases?date_to=9999-12-31")["total"], 12)
        self.call("GET", f"/cases?date_from={day}&date_to={before}", 422)

    def test_invalid_list_parameters_are_rejected(self) -> None:
        for query in ("page=0", "page_size=1000", "sort=text", "language=French"):
            with self.subTest(query=query):
                self.call("GET", f"/cases?{query}", 422)

    def test_created_case_is_stored_and_listed(self) -> None:
        case = self.call("POST", "/cases", 201, json={
            "confirm_synthetic": True,
            "language": "English",
            "text": " I am scared. ",
        })
        self.assertEqual(
            (case["case_id"], case["text"]), ("SYN-USR-0013", "I am scared.")
        )
        self.assertEqual(case["source"], "user_created")
        self.assertEqual(case["review"]["status"], "pending")
        self.assertEqual(self.call("GET", "/cases")["total"], 13)

    def test_unsafe_case_input_is_rejected_without_echo(self) -> None:
        valid = {"confirm_synthetic": True, "language": "English", "text": "ok"}
        for change in (
            {"confirm_synthetic": False},
            {"text": "   "},
            {"text": "x" * 5001},
            {"text": "Call me on 98765 43210"},
            {"text": "Write to someone@example.com"},
            {"data_label": "real"},
        ):
            with self.subTest(change=change):
                error = self.call("POST", "/cases", 422, json={**valid, **change})
                self.assertNotIn("someone@example.com", str(error))
        self.assertEqual(self.call("GET", "/cases")["total"], 12)

    def test_unknown_case_returns_404(self) -> None:
        self.call("GET", "/cases/NOPE", 404)
        self.call("POST", "/cases/NOPE/assessments", 404)
        self.patch_review(404, case="NOPE", status="in_review")

    # Analysis

    def test_text_analysis_explains_evidence_and_is_not_stored(self) -> None:
        result = self.call("POST", "/analysis/text", json={
            "confirm_synthetic": True,
            "text": "I am not afraid. Please help me.",
            "language": "Hindi",
        })
        self.assertEqual(
            [
                (item["indicator"], item["sentence"], item["possibly_negated"])
                for item in result["evidence"]
            ],
            [
                ("fear", "I am not afraid.", True),
                ("urgent_request", "Please help me.", False),
            ],
        )
        self.assertIsNone(result["numeric_confidence"])
        self.assertTrue(result["human_review_required"])
        self.assertTrue(
            any("You selected Hindi" in item for item in result["uncertainty"])
        )
        self.assertEqual(self.rows(Assessment), [])
        actions = {event.action for event in self.rows(AuditEvent)}
        self.assertEqual(actions, {"user_created", "signed_in"})

    def test_text_without_words_is_rejected(self) -> None:
        body = {"confirm_synthetic": True, "text": "?!"}
        self.call("POST", "/analysis/text", 422, json=body)

    # Human review

    def test_full_review_workflow_keeps_ai_output_separate(self) -> None:
        case = self.call("POST", "/cases/SYN-EN-001/assessments", 201)
        ai_result = case["latest_assessment"]["result"]
        self.assertEqual(set(ai_result["indicators"]), {"fear", "threat"})

        def correct(indicator, decision, expected=200, reason=""):
            return self.call(
                "PUT",
                f"/cases/SYN-EN-001/review/corrections/{indicator}",
                expected,
                json={"decision": decision, "reason": reason},
            )

        notes = "/cases/SYN-EN-001/review/notes"
        correct("fear", "rejected", 409)
        self.patch_review(409, conclusion="Too early")
        self.patch_review(409, status="reviewed")

        self.patch_review(status="in_review")
        correct("fear", "confirmed")
        correct("fear", "rejected", reason="Context")
        correct("isolation", "added")
        correct("threat", "added", 409)
        correct("helplessness", "rejected", 409)
        correct("nonsense", "added", 422)
        self.call("POST", notes, 201, json={"text": "Private note"})
        self.call("POST", notes, 422, json={"text": " "})

        self.patch_review(409, status="reviewed")
        done = self.patch_review(
            status="reviewed",
            conclusion="Discuss options",
            support_pathways=["legal", "counselling"],
        )

        self.assertEqual(done["review"]["status"], "reviewed")
        self.assertIsNotNone(done["review"]["completed_at"])
        self.assertEqual(
            {
                item["indicator"]: item["decision"]
                for item in done["review"]["corrections"]
            },
            {"fear": "rejected", "isolation": "added"},
        )
        self.assertEqual(done["latest_assessment"]["result"], ai_result)
        self.assertEqual(done["history"][0]["action"], "status_changed")
        self.assertNotIn("Private note", str(done["history"]))

        reopened = self.patch_review(status="in_review")
        self.assertIsNone(reopened["review"]["completed_at"])

    def test_self_harm_wording_puts_a_case_first_until_reviewed(self) -> None:
        # Negated wording still asks for a person.
        created = self.call("POST", "/cases", 201, json={
            "confirm_synthetic": True,
            "language": "English",
            "text": "I would never hurt myself.",
            "run_analysis": True,
        })
        case_id = created["case_id"]
        self.assertTrue(created["read_now"])

        plain = self.call("GET", "/cases?status=pending&page_size=5")
        self.assertNotIn(case_id, [item["case_id"] for item in plain["items"]])
        queue = "/cases?status=pending&page_size=5&read_now_first=true"
        first = self.call("GET", queue)
        self.assertEqual(first["items"][0]["case_id"], case_id)
        self.assertEqual(first["total"], 13)
        later = self.call("GET", queue + "&page=2")["items"]
        self.assertNotIn(case_id, [item["case_id"] for item in later])
        self.assertEqual(
            len({item["case_id"] for item in first["items"] + later}), 10
        )

        self.patch_review(case=case_id, status="in_review")
        self.assertTrue(self.call("GET", f"/cases/{case_id}")["read_now"])
        done = self.patch_review(
            case=case_id, status="reviewed", conclusion="Read by a person"
        )
        self.assertFalse(done["read_now"])
        reviewed = self.call("GET", "/cases?status=reviewed&read_now_first=true")
        self.assertFalse(reviewed["items"][0]["read_now"])

    def test_unanalyzed_and_old_results_are_marked_not_checked(self) -> None:
        item = self.call("GET", "/cases?search=SYN-EN-002")["items"][0]
        self.assertEqual(
            (item["analyzed"], item["read_now"], item["self_harm_checked"]),
            (False, False, False),
        )
        with Session(self.engine) as session:
            case = session.scalar(select(Case).where(Case.case_id == "SYN-EN-002"))
            case.assessments.append(Assessment(engine_version="2.0.0", result={
                "evidence": [], "indicators": {},
            }))
            session.commit()
        item = self.call("GET", "/cases?search=SYN-EN-002")["items"][0]
        self.assertEqual((item["analyzed"], item["self_harm_checked"]), (True, False))

        self.call("POST", "/cases/SYN-EN-002/assessments", 201)
        item = self.call("GET", "/cases?search=SYN-EN-002")["items"][0]
        self.assertTrue(item["self_harm_checked"])

    def test_read_now_flag_is_never_stored_in_plain_text(self) -> None:
        self.call("POST", "/cases", 201, json={
            "confirm_synthetic": True,
            "language": "English",
            "text": "I want to end my life.",
            "run_analysis": True,
        })
        with self.engine.connect() as connection:
            columns = {
                column["name"]
                for table in ("cases", "assessments", "reviews")
                for column in inspect(connection).get_columns(table)
            }
            stored = connection.execute(text("SELECT result FROM assessments")).all()
        self.assertFalse({"read_now", "self_harm_checked"} & columns)
        self.assertTrue(stored)
        self.assertTrue(all("self_harm" not in str(row[0]) for row in stored))

    def test_rejected_update_changes_nothing(self) -> None:
        self.patch_review(status="in_review")
        self.patch_review(409, status="pending", conclusion="Should roll back")
        case = self.call("GET", "/cases/SYN-EN-001")
        self.assertEqual(case["review"]["conclusion"], "")
        self.assertEqual(len(case["history"]), 1)

    # Analytics

    def test_analytics_and_dashboard_count_stored_records(self) -> None:
        self.call("POST", "/cases/SYN-EN-001/assessments", 201)
        self.call("POST", "/cases/SYN-EN-001/assessments", 201)
        self.patch_review(status="in_review")
        self.patch_review(status="reviewed", conclusion="Done")

        data = self.call("GET", "/analytics")
        self.assertEqual((data["total_cases"], data["analyzed_cases"]), (12, 1))
        self.assertEqual(data["completion_percent"], 8)
        self.assertEqual(
            {item["label"]: item["count"] for item in data["indicators"]},
            {"fear": 1, "threat": 1},
        )
        self.assertEqual(data["analyses_per_day"][0]["count"], 2)
        self.assertEqual(data["reviews_completed_per_day"][0]["count"], 1)

        dashboard = self.call("GET", "/dashboard")
        self.assertEqual(
            (dashboard["awaiting_review"], dashboard["reviewed"]), (11, 1)
        )
        self.assertEqual(dashboard["recent_cases"][0]["case_id"], "SYN-EN-001")
        # Two analyses, two status changes and one saved conclusion.
        self.assertEqual(len(dashboard["recent_activity"]), 5)

        empty = self.call("GET", "/analytics?date_to=2000-01-01")
        self.assertEqual(
            (empty["total_cases"], empty["completion_percent"]), (0, None)
        )

    def test_system_reports_database_and_authentication(self) -> None:
        system = self.call("GET", "/system")
        self.assertEqual(system["database"], "ok")
        self.assertEqual(system["authentication"], "local_accounts")

    # Transcription

    def upload(self, data: bytes, expected: int = 200, **form):
        return self.call(
            "POST",
            "/transcriptions",
            expected,
            files={"file": ("clip.wav", data)},
            data={"confirm_synthetic": "true", **form},
        )

    def sample_bytes(self) -> bytes:
        return (SYNTHETIC_AUDIO_DIR / "synthetic_whisper_smoke_test.wav").read_bytes()

    def test_upload_is_saved_only_on_request_and_can_be_corrected(self) -> None:
        with patch(TRANSCRIBE, return_value=FAKE_TRANSCRIPT):
            result = self.upload(self.sample_bytes())
            self.assertIsNone(result["saved_id"])
            self.assertGreater(result["audio_features"]["duration_seconds"], 5)
            self.assertEqual(self.rows(Transcription), [])
            saved = self.upload(self.sample_bytes(), save="true")["saved_id"]

        fixed = self.call(
            "PATCH", f"/transcriptions/{saved}", json={"corrected_text": "Corrected"}
        )
        self.assertEqual(
            (fixed["machine_text"], fixed["corrected_text"]),
            ("Synthetic example", "Corrected"),
        )
        self.assertEqual(len(self.call("GET", "/transcriptions")), 1)
        self.call("PATCH", "/transcriptions/999", 404, json={"corrected_text": "x"})

    def test_transcript_with_contact_details_is_not_saved(self) -> None:
        transcript = {**FAKE_TRANSCRIPT, "text": "Call 9876543210"}
        with patch(TRANSCRIBE, return_value=transcript):
            result = self.upload(self.sample_bytes(), save="true")
        self.assertIsNone(result["saved_id"])
        self.assertIn("contact details", result["save_message"])
        self.assertEqual(self.rows(Transcription), [])

    def test_invalid_uploads_never_reach_the_model(self) -> None:
        playlist = b"#EXTM3U\n#EXTINF:1,\nfile:///etc/passwd\n"
        with patch(TRANSCRIBE) as model:
            for data in (b"", b"not audio", playlist, b"RIFF0000WAVEbroken"):
                with self.subTest(data=data):
                    self.upload(data, 422)
            self.upload(b"RIFF" + b"0" * (10 * 1024 * 1024), 413)
            self.call(
                "POST", "/transcriptions", 422, data={"confirm_synthetic": "true"}
            )
            self.call(
                "POST",
                "/transcriptions",
                422,
                files={"file": ("a.wav", self.sample_bytes())},
            )
        model.assert_not_called()

    def test_model_failure_is_reported(self) -> None:
        with (
            patch(TRANSCRIBE, side_effect=RuntimeError("secret path")),
            self.assertLogs("backend.app.api.routes.workspace", "ERROR"),
        ):
            error = self.upload(self.sample_bytes(), 503)
        self.assertNotIn("secret path", str(error))

    def test_audio_statistics_count_every_attempt_without_its_words(self) -> None:
        with patch(TRANSCRIBE, return_value=FAKE_TRANSCRIPT):
            result = self.upload(self.sample_bytes())
        self.upload(b"not audio", 422)
        self.assertEqual(result["quality"]["level"], "no_warnings")
        self.assertFalse(result["segments"][0]["uncertain"])
        audio = self.call("GET", "/analytics")["audio"]
        self.assertEqual(audio["attempts"], 2)
        self.assertEqual(
            {item["label"]: item["count"] for item in audio["by_outcome"]},
            {"completed": 1, "rejected": 1},
        )
        self.assertEqual(audio["by_language"], [{"label": "en", "count": 1}])
        self.assertIsNotNone(audio["median_processing_seconds"])

    # Security

    def test_foreign_origins_hosts_and_large_bodies_are_refused(self) -> None:
        url = f"{API}/cases/SYN-EN-001/assessments"
        foreign = {"Origin": "https://evil.example"}
        self.assertEqual(self.client.post(url, headers=foreign).status_code, 403)
        self.assertEqual(
            self.client.get("/health", headers={"Host": "evil.example"}).status_code,
            400,
        )
        large = b"0" * (11 * 1024 * 1024)
        self.assertEqual(self.client.post(url, content=large).status_code, 413)
        self.assertEqual(self.rows(Assessment), [])

    def test_unexpected_errors_hide_details_and_keep_cors(self) -> None:
        with (
            patch(
                "backend.app.services.analytics_service.get_dashboard",
                side_effect=RuntimeError("secret"),
            ),
            self.assertLogs("backend.app.main", "ERROR"),
        ):
            response = self.client.get(
                f"{API}/dashboard", headers={"Origin": "http://localhost:5173"}
            )
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json(), {"detail": "Internal server error"})
        self.assertEqual(
            response.headers["access-control-allow-origin"], "http://localhost:5173"
        )


if __name__ == "__main__":
    unittest.main()
