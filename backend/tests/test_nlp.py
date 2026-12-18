import json
import unittest
from pathlib import Path

from ai_engine.assessment.explanation import analyze_text, split_sentences
from ai_engine.nlp.indicator_detection import detect_indicators
from ai_engine.nlp.emotion_analysis import analyze_emotion_cues
from ai_engine.nlp.language_detection import detect_language
from ai_engine.nlp.text_preprocessing import normalize_text, tokenize_text


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class TextPreprocessingTests(unittest.TestCase):
    def test_normalize_text_collapses_whitespace_and_casefolds(self) -> None:
        self.assertEqual(normalize_text("  I\tFEEL \n Afraid "), "i feel afraid")

    def test_tokenize_text_preserves_english_negation(self) -> None:
        self.assertEqual(
            tokenize_text("I don't feel afraid."),
            ["i", "don't", "feel", "afraid"],
        )

    def test_curly_apostrophe_is_treated_like_a_straight_one(self) -> None:
        self.assertEqual(
            tokenize_text("I don’t feel afraid."),
            ["i", "don't", "feel", "afraid"],
        )

    def test_tokenize_text_preserves_hindi_words(self) -> None:
        self.assertEqual(
            tokenize_text("मुझे डर लगता है।"),
            ["मुझे", "डर", "लगता", "है"],
        )

    def test_empty_text_returns_no_tokens(self) -> None:
        self.assertEqual(tokenize_text(""), [])

    def test_normalize_text_rejects_non_string_input(self) -> None:
        with self.assertRaises(TypeError):
            normalize_text(None)  # type: ignore[arg-type]


class IndicatorDetectionTests(unittest.TestCase):
    def test_returns_matched_evidence_and_prefers_longest_phrase(self) -> None:
        self.assertEqual(
            detect_indicators("Please help me. Someone keeps following me."),
            {
                "threat": ["keeps following"],
                "urgent_request": ["please help"],
            },
        )

    def test_empty_and_unmatched_text_return_no_indicators(self) -> None:
        self.assertEqual(detect_indicators(""), {})
        self.assertEqual(detect_indicators("The weather is clear today."), {})

    def test_detector_rejects_non_string_input(self) -> None:
        with self.assertRaises(TypeError):
            detect_indicators(None)  # type: ignore[arg-type]

    def test_synthetic_examples_match_their_illustrative_indicators(self) -> None:
        dataset_path = PROJECT_ROOT / "data" / "synthetic" / "sample_cases.json"
        dataset = json.loads(dataset_path.read_text(encoding="utf-8"))

        self.assertTrue(all(case["synthetic"] for case in dataset["cases"]))
        for case in dataset["cases"]:
            with self.subTest(case_id=case["case_id"]):
                detected = detect_indicators(case["text"])
                self.assertTrue(
                    set(case["example_indicators"]).issubset(detected),
                    msg=f"Expected illustrative indicators were not detected for "
                    f"{case['case_id']}",
                )


class EmotionAnalysisTests(unittest.TestCase):
    def test_finds_english_distress_and_supportive_cues(self) -> None:
        result = analyze_emotion_cues("I feel worried, but hopeful.")

        self.assertEqual(result["method"], "bilingual_keyword_heuristic")
        self.assertEqual(
            result["cues"],
            [
                {"category": "distress_related", "evidence": ["worried"]},
                {"category": "supportive", "evidence": ["hopeful"]},
            ],
        )

    def test_finds_hindi_cues_and_ignores_simple_negation(self) -> None:
        result = analyze_emotion_cues("मुझे डर नहीं लग रहा, पर मैं उदास हूँ।")

        self.assertEqual(
            result["cues"],
            [{"category": "distress_related", "evidence": ["उदास"]}],
        )

    def test_negated_supportive_words_are_not_reported_as_supportive(self) -> None:
        for text in ("I don’t feel safe.", "I can't feel safe.", "This isn't okay."):
            with self.subTest(text=text):
                self.assertEqual(analyze_emotion_cues(text)["cues"], [])

    def test_no_cues_does_not_claim_wellbeing(self) -> None:
        result = analyze_emotion_cues("The weather is clear.")

        self.assertEqual(result["cues"], [])
        self.assertIn("absence of a cue does not indicate wellbeing", result["limitations"])


class ExplanationTests(unittest.TestCase):
    def test_splits_english_and_hindi_sentences(self) -> None:
        self.assertEqual(
            split_sentences("मुझे डर है। Help me!\nOk"),
            ["मुझे डर है।", "Help me!", "Ok"],
        )

    def test_identifies_dataset_and_unknown_languages(self) -> None:
        dataset_path = PROJECT_ROOT / "data" / "synthetic" / "sample_cases.json"
        dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
        examples = [(case["text"], case["language"]) for case in dataset["cases"]]
        examples += [("", "Undetermined"), ("Привет мир", "Undetermined")]
        for text, expected in examples:
            with self.subTest(text=text):
                self.assertEqual(detect_language(text)["language"], expected)

    def test_no_match_is_not_described_as_safe(self) -> None:
        result = analyze_text("The weather is clear today.")
        self.assertEqual(result["evidence"], [])
        self.assertIn("not evidence that the person is well", result["summary"])


if __name__ == "__main__":
    unittest.main()
