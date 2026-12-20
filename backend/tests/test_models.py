"""Experimental model predictions: separation from the rules and honest failure."""

import sys
import unittest
from unittest.mock import patch

import isolated_env  # noqa: F401  (must come before anything from backend)
from accounts import API
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import model_service
from backend.app.services.model_service import ModelUnavailable, TransformerWorker
from test_workspace import WorkspaceTestCase


# Stands in for ml.inference.worker and speaks the same protocol.
FAKE_WORKER = """
import json, os, sys
print(json.dumps({"ready": True, "sha256": "abc"}), flush=True)
for line in sys.stdin:
    texts = json.loads(line)["texts"]
    if texts == ["crash"]: sys.exit(1)
    if texts == ["hang"]:
        import time; time.sleep(60)
    if texts == ["key"]:
        texts = [name for name in os.environ if name.startswith("SAHAARA_")]
    print(json.dumps({"probabilities": [len(t) / 100 for t in texts]}), flush=True)
"""


class WorkerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.worker = TransformerWorker([sys.executable, "-c", FAKE_WORKER], 20, 2)
        self.addCleanup(self.worker.stop)

    def test_answers_and_is_started_once(self) -> None:
        self.assertEqual(self.worker.predict_known(["घर", "ab"]), [0.02, 0.02])
        process = self.worker._process
        self.worker.predict_known(["abc"])
        self.assertIs(self.worker._process, process)
        self.assertEqual(self.worker.sha256, "abc")
        self.assertEqual(self.worker.predict_known([]), [])

    def test_the_encryption_key_is_not_passed_on(self) -> None:
        self.assertEqual(self.worker.predict_known(["key"]), [])

    def test_recovers_after_a_crash_and_a_timeout(self) -> None:
        for text in ("crash", "hang"):
            with self.subTest(text), self.assertRaises(ModelUnavailable):
                self.worker.predict_known([text])
            self.assertEqual(self.worker.predict_known(["a"]), [0.01])

    def test_a_missing_program_is_reported(self) -> None:
        with self.assertRaises(ModelUnavailable):
            TransformerWorker(["no-such-program"]).predict_known(["a"])


class ModelRouteTests(WorkspaceTestCase):
    BODY = {"confirm_synthetic": True, "text": "I feel scared. The sky is blue."}

    def test_needs_a_signed_in_user(self) -> None:
        stranger = TestClient(app, base_url="http://localhost")
        self.assertEqual(stranger.get(f"{API}/models").status_code, 401)
        self.assertEqual(
            stranger.post(f"{API}/models/predict", json=self.BODY).status_code, 401
        )

    def test_app_works_when_every_model_is_off(self) -> None:
        result = self.client.post(f"{API}/models/predict", json=self.BODY).json()
        self.assertTrue(all(m["sentences"] is None for m in result["models"]))
        self.assertTrue(all("Switched off" in m["reason"] for m in result["models"]))
        self.assertEqual(result["agreement"], [None, None])
        rules = self.client.post(f"{API}/analysis/text", json=self.BODY)
        self.assertEqual(rules.status_code, 200)

    def test_predictions_stay_per_sentence_and_show_disagreement(self) -> None:
        def run(name, sentences):
            first = "distress_wording" if name == "baseline_v2" else "uncertain"
            second = "no_distress_wording" if name == "baseline_v2" else first
            return [
                {"sentence": s, "label": label, "probability": 0.6, "words": [],
                 "explained": False}
                for s, label in zip(sentences, (first, second))
            ]

        with patch.object(model_service, "_run", side_effect=run):
            result = self.client.post(f"{API}/models/predict", json=self.BODY).json()
        self.assertEqual(result["agreement"], ["uncertain", "uncertain"])
        self.assertEqual(result["source"], "trained_model")
        # There is no verdict for the whole text.
        self.assertEqual(
            set(result),
            {"models", "agreement", "sentences_not_checked", "source", "experimental"},
        )
        self.assertEqual(model_service._agreement(["a", "b"]), "disagree")
        self.assertEqual(model_service._agreement(["a", "a"]), "agree")

    def test_an_unexpected_failure_is_contained_and_not_quoted(self) -> None:
        with (
            patch.object(model_service, "_run", side_effect=ValueError("I feel scared")),
            self.assertLogs(model_service.logger, "ERROR") as logs,
        ):
            response = self.client.post(f"{API}/models/predict", json=self.BODY)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("scared", "".join(logs.output))
        self.assertIn("failed", response.json()["models"][0]["reason"])

    def test_overview_without_a_registry_is_empty(self) -> None:
        with patch.object(model_service, "REGISTRY_PATH", model_service.PROJECT_ROOT / "x"):
            result = self.client.get(f"{API}/models").json()
        self.assertIsNone(result["registry"])
        self.assertEqual(len(result["available"]), 2)


if __name__ == "__main__":
    unittest.main()
