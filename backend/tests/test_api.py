import unittest

from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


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


if __name__ == "__main__":
    unittest.main()
