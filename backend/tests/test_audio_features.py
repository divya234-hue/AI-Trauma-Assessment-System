import math
import unittest
import wave
from array import array
from pathlib import Path
from tempfile import NamedTemporaryFile

from ai_engine.speech.audio_features import extract_audio_features
from ai_engine.speech.speech_to_text import SYNTHETIC_AUDIO_DIR


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_RATE = 16_000


class AudioFeatureTests(unittest.TestCase):
    def create_wav(self, samples: array) -> Path:
        with NamedTemporaryFile(
            dir=SYNTHETIC_AUDIO_DIR,
            suffix=".wav",
            delete=False,
        ) as audio_file:
            path = Path(audio_file.name)

        self.addCleanup(path.unlink, missing_ok=True)
        with wave.open(str(path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(SAMPLE_RATE)
            wav_file.writeframes(samples.tobytes())
        return path.resolve()

    def test_extracts_features_from_synthetic_signal_with_internal_pause(self) -> None:
        tone = array(
            "h",
            (
                int(8_000 * math.sin(2 * math.pi * 220 * sample / SAMPLE_RATE))
                for sample in range(SAMPLE_RATE // 2)
            ),
        )
        silence = array("h", [0] * SAMPLE_RATE)
        audio_path = self.create_wav(tone + silence + tone)

        result = extract_audio_features(audio_path)

        self.assertEqual(result["status"], "features_extracted")
        self.assertGreater(result["duration_seconds"], 0)
        self.assertGreater(result["non_silent_duration_seconds"], 0)
        self.assertGreaterEqual(result["internal_pause_count"], 1)
        self.assertGreater(sum(result["internal_pause_durations_seconds"]), 0)
        self.assertIsNotNone(result["pitch_median_hz"])
        self.assertEqual(result["data_label"], "synthetic")
        self.assertTrue(result["human_review_required"])
        self.assertIsNone(result["words_per_minute"])

    def test_words_per_minute_uses_reviewed_transcript_and_total_duration(self) -> None:
        tone = array(
            "h",
            (
                int(8_000 * math.sin(2 * math.pi * 220 * sample / SAMPLE_RATE))
                for sample in range(SAMPLE_RATE)
            ),
        )
        audio_path = self.create_wav(tone)

        result = extract_audio_features(
            audio_path,
            reviewed_transcript="Please help me.",
        )

        self.assertEqual(result["transcript_word_count"], 3)
        self.assertEqual(
            result["words_per_minute"],
            round(3 / result["duration_seconds"] * 60, 2),
        )

    def test_silence_is_reported_without_claiming_speech_was_detected(self) -> None:
        silence = array("h", [0] * SAMPLE_RATE)
        audio_path = self.create_wav(silence)

        result = extract_audio_features(audio_path)

        self.assertEqual(result["status"], "no_non_silent_audio")
        self.assertEqual(result["non_silent_duration_seconds"], 0)
        self.assertIsNone(result["pitch_median_hz"])

    def test_rejects_audio_outside_synthetic_directory(self) -> None:
        with self.assertRaisesRegex(ValueError, "under data/synthetic"):
            extract_audio_features(PROJECT_ROOT / ".gitignore")

    def test_rejects_non_audio_file_inside_synthetic_directory(self) -> None:
        with self.assertRaisesRegex(ValueError, "unsupported audio format"):
            extract_audio_features(SYNTHETIC_AUDIO_DIR / "sample_cases.json")


if __name__ == "__main__":
    unittest.main()
