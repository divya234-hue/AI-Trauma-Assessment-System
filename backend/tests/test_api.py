import isolated_env  # noqa: F401  (must come first)
import unittest
from unittest.mock import patch

from accounts import sign_in_administrator
from fastapi.testclient import TestClient

from backend.app.database.init_db import init_db
from backend.app.main import app
from ai_engine.speech.speech_to_text import SYNTHETIC_AUDIO_DIR


client = TestClient(app, base_url="http://localhost")


def setUpModule() -> None:
    init_db()
    sign_in_administrator(client)


class AssessmentAPITests(unittest.TestCase):
    def test_health_endpoint_discloses_synthetic_only_mode(self) -> None:
        response = client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "data_mode": "synthetic_only",
                "human_review_required": True,
            },
        )

    def test_cors_allows_only_the_local_frontend(self) -> None:
        for origin, allowed in (
            ("http://localhost:5173", "http://localhost:5173"),
            ("https://example.com", None),
        ):
            with self.subTest(origin=origin):
                response = client.options(
                    "/api/v1/assessments/questionnaire/assess",
                    headers={
                        "Origin": origin,
                        "Access-Control-Request-Method": "POST",
                        "Access-Control-Request-Headers": "content-type",
                    },
                )
                self.assertEqual(
                    response.headers.get("access-control-allow-origin"), allowed
                )

    def test_lists_only_synthetic_case_identifiers(self) -> None:
        response = client.get("/api/v1/assessments/synthetic-cases")

        self.assertEqual(response.status_code, 200)
        cases = response.json()
        self.assertTrue(cases)
        self.assertTrue(all(case["data_label"] == "synthetic" for case in cases))
        self.assertTrue(all("text" not in case for case in cases))

    def test_assessment_returns_experimental_count_and_no_risk_category(self) -> None:
        response = client.get("/api/v1/assessments/SYN-EN-001")

        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["score"], 2)
        self.assertIsNone(result["risk_category"])
        self.assertEqual(result["data_label"], "synthetic")
        self.assertTrue(result["human_review_required"])
        self.assertFalse(result["clinically_validated"])

    def test_unknown_case_id_returns_not_found(self) -> None:
        response = client.get("/api/v1/assessments/REAL-CASE-001")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Synthetic case not found")

    def test_questionnaire_is_available_in_hindi_and_not_stored(self) -> None:
        response = client.get("/api/v1/assessments/questionnaire?language=hi")

        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["language"], "hi")
        self.assertEqual(len(result["questions"]), 4)
        self.assertEqual(result["data_handling"], "not_stored")
        self.assertIn("निदान", result["notice"])

    def test_questionnaire_rejects_unsupported_language(self) -> None:
        response = client.get("/api/v1/assessments/questionnaire?language=fr")

        self.assertEqual(response.status_code, 422)

    def test_follow_up_questions_are_triggered_by_answers(self) -> None:
        response = client.post(
            "/api/v1/assessments/questionnaire/follow-ups",
            json={
                "consent_to_process": True,
                "language": "en",
                "responses": {
                    "daily_impact": 4,
                    "support_access": 3,
                    "coping_confidence": 1,
                },
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {question["id"] for question in response.json()["follow_up_questions"]},
            {"impact_support", "support_preference", "coping_next_step"},
        )

    def test_questionnaire_assessment_explains_completeness_and_heuristics(self) -> None:
        response = client.post(
            "/api/v1/assessments/questionnaire/assess",
            json={
                "consent_to_process": True,
                "language": "en",
                "responses": {"distress_today": 4, "support_access": 3},
                "reflection": "I feel worried but hopeful.",
            },
        )

        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["response_completeness_percent"], 50)
        self.assertIn("not model", result["completeness_notice"])
        self.assertEqual(len(result["observations"]), 2)
        self.assertEqual(result["emotional_language"]["method"], "bilingual_keyword_heuristic")
        self.assertEqual(result["data_handling"], "not_stored")
        self.assertNotIn("I feel worried", response.text)

    def test_questionnaire_requires_explicit_consent(self) -> None:
        response = client.post(
            "/api/v1/assessments/questionnaire/assess",
            json={"language": "en", "responses": {}},
        )

        self.assertEqual(response.status_code, 422)

    def test_questionnaire_rejects_declined_consent(self) -> None:
        response = client.post(
            "/api/v1/assessments/questionnaire/assess",
            json={
                "consent_to_process": False,
                "language": "en",
                "responses": {},
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_questionnaire_rejects_unprompted_answers_and_out_of_range_values(self) -> None:
        invalid_cases = (
            {"responses": {"unknown": 2}},
            {"responses": {"daily_impact": 5}},
        )
        for invalid in invalid_cases:
            with self.subTest(invalid=invalid):
                response = client.post(
                    "/api/v1/assessments/questionnaire/assess",
                    json={
                        "consent_to_process": True,
                        "language": "en",
                        **invalid,
                    },
                )
                self.assertEqual(response.status_code, 422)

    def test_synthetic_transcription_route_uses_only_bundled_audio(self) -> None:
        synthetic_result = {
            "status": "completed",
            "text": "Synthetic example",
            "language": "en",
            "language_probability": 0.9,
            "segments": [],
            "model_size": "small",
            "data_label": "synthetic",
            "human_review_required": True,
            "operator_correction_required": True,
            "notice": "Review this transcription.",
        }
        with patch(
            "backend.app.api.routes.assessment.transcribe_audio",
            return_value=synthetic_result,
        ) as transcribe:
            response = client.post(
                "/api/v1/assessments/transcriptions/synthetic",
                json={
                    "audio_id": "synthetic_hindi_whisper_smoke_test.wav",
                    "language": "hi",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data_label"], "synthetic")
        transcribe.assert_called_once_with(
            SYNTHETIC_AUDIO_DIR / "synthetic_hindi_whisper_smoke_test.wav",
            language="hi",
        )

    def test_transcription_failure_is_reported_without_internal_details(self) -> None:
        with (
            patch(
                "backend.app.api.routes.assessment.transcribe_audio",
                side_effect=RuntimeError("internal model path"),
            ),
            self.assertLogs("backend.app.api.routes.assessment", "ERROR"),
        ):
            response = client.post(
                "/api/v1/assessments/transcriptions/synthetic",
                json={"audio_id": "synthetic_whisper_smoke_test.wav"},
            )

        self.assertEqual(response.status_code, 503)
        self.assertNotIn("internal model path", response.text)

    def test_synthetic_transcription_route_rejects_arbitrary_audio_path(self) -> None:
        response = client.post(
            "/api/v1/assessments/transcriptions/synthetic",
            json={"audio_id": "..\\.env", "language": "en"},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
