import unittest
from pathlib import Path
from tempfile import NamedTemporaryFile
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ai_engine.speech.speech_to_text import (
    SYNTHETIC_AUDIO_DIR,
    transcribe_audio,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class SpeechToTextTests(unittest.TestCase):
    def create_audio_file(self, contents: bytes = b"synthetic audio placeholder") -> Path:
        with NamedTemporaryFile(
            dir=SYNTHETIC_AUDIO_DIR,
            suffix=".wav",
            delete=False,
        ) as audio_file:
            audio_file.write(contents)

        path = Path(audio_file.name)
        self.addCleanup(path.unlink, missing_ok=True)
        return path.resolve()

    def test_rejects_audio_outside_synthetic_directory(self) -> None:
        with self.assertRaisesRegex(ValueError, "under data/synthetic"):
            transcribe_audio(PROJECT_ROOT / ".gitignore")

    def test_rejects_non_audio_file_inside_synthetic_directory(self) -> None:
        with self.assertRaisesRegex(ValueError, "unsupported audio format"):
            transcribe_audio(SYNTHETIC_AUDIO_DIR / "sample_cases.json")

    def test_rejects_empty_audio_file(self) -> None:
        empty_audio = self.create_audio_file(contents=b"")
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            transcribe_audio(empty_audio)

    def test_rejects_unsupported_language_without_loading_model(self) -> None:
        audio_path = self.create_audio_file()
        with patch("ai_engine.speech.speech_to_text._load_model") as load_model:
            with self.assertRaisesRegex(ValueError, "language must be"):
                transcribe_audio(audio_path, language="fr")

        load_model.assert_not_called()

    def test_accepts_english_hindi_and_auto_detected_language(self) -> None:
        audio_path = self.create_audio_file()
        language_cases = ((" EN ", "en", "en"), ("hi", "hi", "hi"), (None, None, "en"))

        for requested_language, model_language, detected_language in language_cases:
            with self.subTest(language=requested_language):
                model = Mock()
                model.transcribe.return_value = (
                    iter([SimpleNamespace(start=0.0, end=1.0, text=" Sample text ")]),
                    SimpleNamespace(
                        language=detected_language,
                        language_probability=0.99,
                    ),
                )
                with patch(
                    "ai_engine.speech.speech_to_text._load_model",
                    return_value=model,
                ) as load_model:
                    result = transcribe_audio(audio_path, language=requested_language)

                load_model.assert_called_once_with()
                model.transcribe.assert_called_once_with(
                    str(audio_path),
                    language=model_language,
                    task="transcribe",
                )
                self.assertEqual(result["status"], "completed")
                self.assertEqual(result["text"], "Sample text")
                self.assertEqual(result["language"], detected_language)
                self.assertTrue(result["human_review_required"])
                self.assertTrue(result["operator_correction_required"])

    def test_empty_model_output_requires_human_review(self) -> None:
        audio_path = self.create_audio_file()
        model = Mock()
        model.transcribe.return_value = (
            iter([]),
            SimpleNamespace(language="hi", language_probability=0.8),
        )
        with patch(
            "ai_engine.speech.speech_to_text._load_model",
            return_value=model,
        ):
            result = transcribe_audio(audio_path, language="hi")

        self.assertEqual(result["status"], "no_speech_detected")
        self.assertEqual(result["text"], "")
        self.assertTrue(result["human_review_required"])


if __name__ == "__main__":
    unittest.main()
