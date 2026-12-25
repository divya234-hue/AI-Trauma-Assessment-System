import unittest

from ai_engine.assessment.svi_calculator import calculate_svi


class SVICalculatorTests(unittest.TestCase):
    def test_counts_each_matched_indicator_type_once(self) -> None:
        result = calculate_svi(
            {
                "urgent_request": ["please help", "need help"],
                "fear": ["afraid"],
            },
            synthetic=True,
        )

        self.assertEqual(result["score"], 2)
        self.assertEqual(result["indicators_counted"], ["fear", "urgent_request"])
        # Nine indicators; self-harm wording is never counted.
        self.assertEqual(result["maximum_possible_score"], 8)
        self.assertIsNone(result["risk_category"])
        self.assertTrue(result["human_review_required"])
        self.assertFalse(result["clinically_validated"])

    def test_empty_indicators_return_zero_without_a_risk_category(self) -> None:
        result = calculate_svi({}, synthetic=True)

        self.assertEqual(result["score"], 0)
        self.assertEqual(result["indicators_counted"], [])
        self.assertIsNone(result["risk_category"])

    def test_rejects_non_synthetic_input(self) -> None:
        with self.assertRaisesRegex(ValueError, "synthetic examples only"):
            calculate_svi({"fear": ["afraid"]}, synthetic=False)

    def test_rejects_unknown_indicator_names(self) -> None:
        with self.assertRaisesRegex(ValueError, "unsupported indicator"):
            calculate_svi({"unknown": ["example"]}, synthetic=True)

    def test_rejects_malformed_evidence(self) -> None:
        with self.assertRaisesRegex(ValueError, "non-empty strings"):
            calculate_svi({"fear": [""]}, synthetic=True)


if __name__ == "__main__":
    unittest.main()
