import json
import unittest
from pathlib import Path

from ai_engine.assessment.explanation import analyze_text, split_sentences
from ai_engine.nlp.indicator_detection import detect_indicators, find_indicator_matches
from ai_engine.nlp.emotion_analysis import analyze_emotion_cues
from ai_engine.nlp.language_detection import detect_language
from ai_engine.nlp.spelling import canonical_token
from ai_engine.nlp.text_preprocessing import (
    normalize_text,
    tokenize_text,
    tokenize_with_spans,
)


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


    def test_spans_point_at_the_original_text_and_count_clauses(self) -> None:
        text = "I DON\u2019T know \u2014 मुझे डर है।\nक्\u200dया?"
        spans = tokenize_with_spans(text)
        self.assertEqual(
            [span.token for span in spans],
            ["i", "don't", "know", "मुझे", "डर", "है", "क्या"],
        )
        self.assertEqual(text[spans[1].start : spans[1].end], "DON\u2019T")
        self.assertEqual(len({span.clause for span in spans}), 3)
        with self.assertRaises(TypeError):
            tokenize_with_spans(None)  # type: ignore[arg-type]

    def test_spelling_variants_share_one_form_and_words_are_not_guessed(self) -> None:
        for spelling, expected in (
            ("nhi", "nahi"), ("bohot", "bahut"), ("scaaaared", "scared"),
            ("dhamkiyan", "dhamki"), ("ज़रूरत", "जरूरत"), ("चाहिये", "चाहिए"),
            ("shared", "shared"), ("sacred", "sacred"), ("naya", "naya"),
        ):
            with self.subTest(spelling=spelling):
                self.assertEqual(
                    canonical_token(normalize_text(spelling)), expected
                )


class IndicatorDetectionTests(unittest.TestCase):
    def test_challenge_cases_for_spelling_negation_and_context(self) -> None:
        path = PROJECT_ROOT / "data" / "synthetic" / "indicator_challenge_cases.json"
        for case in json.loads(path.read_text(encoding="utf-8"))["cases"]:
            found = {"evidence": set(), "negated": set(), "everyday_meaning": set()}
            for match in find_indicator_matches(case["text"]):
                found[match["status"]].add(match["indicator"])
            with self.subTest(case=case["case_id"], text=case["text"]):
                self.assertEqual(found, {key: set(case[key]) for key in found})

    def test_every_match_quotes_the_exact_original_text(self) -> None:
        text = "Main  bahut DARR bhi lagta hai\u2026 Mujhe dar nahi, kehte hain."
        matches = find_indicator_matches(text)
        self.assertEqual(
            [(text[m["start"] : m["end"]], m["status"]) for m in matches],
            [("DARR bhi lagta", "evidence"), ("dar", "negated")],
        )
        self.assertEqual(matches[0]["listed_phrase"], "darr lagta")
        self.assertTrue(matches[1]["note"])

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

    def test_negated_and_everyday_matches_are_shown_but_not_counted(self) -> None:
        result = analyze_text("I am not afraid. The following day I was alone.")
        self.assertEqual(result["indicators"], {"isolation": ["alone"]})
        self.assertEqual(result["score"], 1)
        self.assertEqual(
            [(item["status"], item["sentence"]) for item in result["evidence"]],
            [
                ("negated", "I am not afraid."),
                ("everyday_meaning", "The following day I was alone."),
                ("evidence", "The following day I was alone."),
            ],
        )
        self.assertIn("2 more matches were set aside", result["summary"])

    def test_only_set_aside_matches_never_read_as_wellbeing(self) -> None:
        result = analyze_text("Mujhe darr nhi lagta.")
        self.assertEqual(result["indicators"], {})
        self.assertIn("not evidence that the person is well", result["summary"])
        self.assertTrue(
            any("other words" in reason for reason in result["uncertainty"])
        )

    def test_no_match_is_not_described_as_safe(self) -> None:
        result = analyze_text("The weather is clear today.")
        self.assertEqual(result["evidence"], [])
        self.assertIn("not evidence that the person is well", result["summary"])


class NewIndicatorTests(unittest.TestCase):
    """Engine 3.x: violence, confinement, threats and self-harm wording."""

    def assert_found(self, text: str, expected: set[str]) -> None:
        self.assertEqual(set(detect_indicators(text)), expected, text)

    def statuses(self, text: str) -> list[tuple[str, str]]:
        return [
            (item["indicator"], item["status"])
            for item in find_indicator_matches(text)
        ]

    def test_reported_missed_sentences_are_found(self) -> None:
        cases = [
            ("He beats me every night and I hide in the bathroom.", {"physical_violence"}),
            ("My husband locks me in the room and took my phone.", {"confinement_control"}),
            ("He said he will kill me if I tell anyone.", {"threat"}),
            ("I want to end my life.", {"self_harm_wording"}),
            (
                "Mujhe roz maarta hai, main ghar se nahi nikal sakti.",
                {"physical_violence", "confinement_control"},
            ),
            ("वह मुझे रोज़ मारता है।", {"physical_violence"}),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assert_found(text, expected)

    def test_reported_false_isolation_is_set_aside_and_visible(self) -> None:
        for text in (
            "Nobody was hurt, everyone is fine.",
            "I was alone in the office finishing work, it was nice.",
        ):
            with self.subTest(text=text):
                self.assertEqual(detect_indicators(text), {})
                statuses = self.statuses(text)
                self.assertTrue(statuses, "the set-aside match must stay visible")
                self.assertTrue(all(s == "everyday_meaning" for _, s in statuses))

    def test_everyday_uses_are_set_aside_not_dropped(self) -> None:
        for text in (
            "We left early to beat the traffic.",
            "I was killing time before the bus came.",
            "I locked my phone and went to sleep.",
            "Usne photo maari aur sabko bheji.",
        ):
            with self.subTest(text=text):
                self.assertEqual(detect_indicators(text), {})
                self.assertIn("everyday_meaning", {s for _, s in self.statuses(text)})

    def test_control_wording_with_not_is_evidence(self) -> None:
        for text in (
            "He won't let me leave the house.",
            "Main ghar se nahi nikal sakti.",
        ):
            with self.subTest(text=text):
                self.assert_found(text, {"confinement_control"})

    def test_negated_violence_is_set_aside(self) -> None:
        for text in ("He never hits me.", "Woh kabhi nahi maarta."):
            with self.subTest(text=text):
                self.assertEqual(detect_indicators(text), {})
                self.assertIn(("physical_violence", "negated"), self.statuses(text))

    def test_threats_against_family_and_in_hindi(self) -> None:
        for text in (
            "He said he will take my children away.",
            "Usne kaha jaan se maar dega.",
            "वह कहता है कि जान से मार देगा।",
        ):
            with self.subTest(text=text):
                self.assertIn("threat", detect_indicators(text))

    def test_self_harm_wording_is_never_counted(self) -> None:
        result = analyze_text("I want to end my life.")
        self.assertIn("self_harm_wording", result["indicators"])
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["maximum_possible_score"], 8)
        self.assertFalse(any("risk" in key for key in result))
        self.assertTrue(result["summary"].startswith("Self-harm wording was found."))

    def test_negated_self_harm_wording_still_asks_for_a_person(self) -> None:
        result = analyze_text("I would never hurt myself.")
        self.assertEqual(result["indicators"], {})
        self.assertIn(
            ("self_harm_wording", "negated"),
            [(item["indicator"], item["status"]) for item in result["evidence"]],
        )
        self.assertIn("A person must read this text now", result["summary"])

    def test_engine_version(self) -> None:
        self.assertEqual(analyze_text("I am scared.")["engine_version"], "3.1.0")

    def test_violence_without_a_person_is_unclear_not_everyday(self) -> None:
        for text in ("Papa ne belt se peeta.", "He hit.", "Usne laat maari."):
            with self.subTest(text=text):
                self.assertEqual(detect_indicators(text), {})
                matches = find_indicator_matches(text)
                self.assertTrue(matches)
                for match in matches:
                    self.assertEqual(
                        (match["indicator"], match["status"]),
                        ("physical_violence", "unclear"),
                    )
                    self.assertIn("meaning is unclear", match["note"])
                    self.assertNotIn("everyday", match["note"].lower())

    def test_clear_everyday_objects_stay_everyday_language(self) -> None:
        for text in (
            "I hit the gym every morning.",
            "We left early to beat the traffic.",
            "Usne ball ko maara.",
        ):
            with self.subTest(text=text):
                self.assertEqual(
                    {s for _, s in self.statuses(text)}, {"everyday_meaning"}
                )

    def test_self_harm_wording_is_not_also_a_violence_or_threat_match(self) -> None:
        for text in ("I keep thinking about killing myself.", "I would never hurt myself."):
            with self.subTest(text=text):
                self.assertEqual(
                    {indicator for indicator, _ in self.statuses(text)},
                    {"self_harm_wording"},
                )

    def test_a_body_part_after_a_possessive_counts_as_a_person(self) -> None:
        for text in ("He burned my hand.", "She slapped my face."):
            with self.subTest(text=text):
                self.assert_found(text, {"physical_violence"})

    def test_unclear_match_is_explained_but_not_counted(self) -> None:
        result = analyze_text("Papa ne belt se peeta.")
        self.assertEqual(result["score"], 0)
        self.assertIn("unclear", result["summary"])
        self.assertTrue(any("no person named" in r for r in result["uncertainty"]))


if __name__ == "__main__":
    unittest.main()
