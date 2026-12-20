import unittest

import numpy as np

from ai_engine.speech.transcript_quality import (
    assess_transcript,
    is_uncertain_segment,
    measure_recording,
)


RATE = 16_000


def speech_like(seconds: float = 4.0, level: float = 0.3) -> np.ndarray:
    """A tone that is switched on and off, like words and pauses."""
    time = np.arange(int(seconds * RATE)) / RATE
    tone = level * np.sin(2 * np.pi * 200 * time)
    return (tone * (np.floor(time * 2) % 2 == 0)).astype(np.float32)


def segment(logprob: float = -0.2, silence: float = 0.01, ratio: float = 1.2) -> dict:
    return {
        "start": 0.0,
        "end": 1.0,
        "text": "words",
        "average_log_probability": logprob,
        "no_speech_probability": silence,
        "compression_ratio": ratio,
    }


def transcript(*segments: dict, text: str = "words", probability: float = 0.95) -> dict:
    return {
        "text": text,
        "segments": list(segments),
        "language_probability": probability,
    }


def codes(*arguments, **options) -> set[str]:
    return {w["code"] for w in assess_transcript(*arguments, **options)["warnings"]}


class TranscriptQualityTests(unittest.TestCase):
    def test_clear_recording_has_no_warnings_and_claims_no_accuracy(self) -> None:
        result = assess_transcript(transcript(segment()), speech_like(), RATE, "en")
        self.assertEqual((result["level"], result["warnings"]), ("no_warnings", []))
        self.assertIn("does not mean", result["explanation"])

    def test_model_figures_lead_to_warnings(self) -> None:
        for bad, expected, level in (
            (segment(logprob=-1.5), {"unsure_words"}, "check_carefully"),
            (segment(ratio=3.0), {"repetition"}, "unreliable"),
            (
                segment(logprob=-1.5, silence=0.9),
                {"unsure_words", "invented_words"},
                "unreliable",
            ),
        ):
            with self.subTest(expected=expected):
                result = assess_transcript(
                    transcript(segment(), bad), speech_like(), RATE, "en"
                )
                self.assertEqual({w["code"] for w in result["warnings"]}, expected)
                self.assertEqual(result["level"], level)
                self.assertTrue(is_uncertain_segment(bad))
        self.assertFalse(is_uncertain_segment(segment()))

    def test_noise_low_volume_distortion_and_length_are_noticed(self) -> None:
        words = transcript(segment())
        noise = np.random.default_rng(0).normal(0, 0.1, 4 * RATE)
        noisy = (speech_like() * 0.5 + noise).astype(np.float32)
        for samples, expected in (
            (noisy, "noisy"),
            (speech_like(level=0.002), "quiet"),
            (np.clip(speech_like(level=3.0), -1, 1), "clipped"),
            (speech_like(seconds=0.6), "short"),
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, codes(words, samples, RATE, "en"))

    def test_language_problems_are_noticed(self) -> None:
        unsure = transcript(segment(), probability=0.4)
        self.assertEqual(codes(unsure, speech_like(), RATE, None), {"unsure_language"})
        self.assertEqual(codes(unsure, speech_like(), RATE, "en"), set())
        latin = transcript(segment(), text="mujhe madad")
        self.assertEqual(codes(latin, speech_like(), RATE, "hi"), {"wrong_script"})
        self.assertEqual(codes(latin, speech_like(), RATE, "hinglish"), set())

    def test_silence_is_reported_without_errors(self) -> None:
        silent = np.zeros(2 * RATE, np.float32)
        result = assess_transcript(transcript(text=""), silent, RATE, None)
        self.assertEqual(result["level"], "unreliable")
        self.assertLessEqual({"no_speech", "quiet"}, {
            warning["code"] for warning in result["warnings"]
        })
        self.assertEqual(measure_recording(silent, RATE)["clipped_percent"], 0)
        with self.assertRaises(ValueError):
            assess_transcript(transcript(), np.zeros(0, np.float32), RATE, None)


if __name__ == "__main__":
    unittest.main()
