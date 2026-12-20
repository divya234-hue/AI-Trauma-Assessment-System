import json
import unittest
from pathlib import Path
from tempfile import NamedTemporaryFile
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from ai_engine.speech.error_rates import count_errors, edit_distance
from ai_engine.speech.speech_to_text import (
    HINGLISH_PROMPT,
    SYNTHETIC_AUDIO_DIR,
    speech_device,
    transcribe_audio,
    transcribe_samples,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def segment(text: str) -> SimpleNamespace:
    return SimpleNamespace(
        start=0.0,
        end=1.0,
        text=text,
        avg_logprob=-0.2,
        no_speech_prob=0.01,
        compression_ratio=1.1,
    )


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
                    iter([segment(" Sample text ")]),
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
                    vad_filter=True,
                )
                self.assertEqual(result["status"], "completed")
                self.assertEqual(result["text"], "Sample text")
                self.assertEqual(result["language"], detected_language)
                self.assertTrue(result["human_review_required"])
                self.assertTrue(result["operator_correction_required"])

    def test_hinglish_uses_hindi_with_a_mixed_script_hint(self) -> None:
        model = Mock()
        model.transcribe.return_value = (
            iter([segment("मुझे help चाहिए")]),
            SimpleNamespace(language="hi", language_probability=1.0),
        )
        with patch(
            "ai_engine.speech.speech_to_text._load_model", return_value=model
        ):
            result = transcribe_samples(np.zeros(16_000, np.float32), "hinglish")
        options = model.transcribe.call_args.kwargs
        self.assertEqual(options["language"], "hi")
        self.assertEqual(options["initial_prompt"], HINGLISH_PROMPT)
        self.assertEqual(result["language"], "hinglish")

    def test_speech_detected_as_urdu_is_written_in_hindi(self) -> None:
        def answer(language: str, text: str) -> tuple:
            return (
                iter([segment(text)]),
                SimpleNamespace(language=language, language_probability=0.6),
            )

        model = Mock()
        model.transcribe.side_effect = [answer("ur", "مدد"), answer("hi", "मदद")]
        with patch(
            "ai_engine.speech.speech_to_text._load_model", return_value=model
        ):
            result = transcribe_samples(np.zeros(16_000, np.float32), None)
        self.assertEqual((result["language"], result["text"]), ("hi", "मदद"))
        self.assertEqual(result["language_probability"], 0.6)

    def test_missing_gpu_libraries_fall_back_to_the_cpu(self) -> None:
        self.addCleanup(speech_device.cache_clear)
        for devices, error, expected in (
            (0, None, "CPU"), (1, OSError, "CPU"), (1, None, "GPU"),
        ):
            speech_device.cache_clear()
            with (
                self.subTest(devices=devices, error=error),
                patch("ctranslate2.get_cuda_device_count", return_value=devices),
                patch("ctypes.CDLL", side_effect=error),
                patch.dict("os.environ"),
            ):
                self.assertEqual(speech_device(), expected)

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


class ErrorRateTests(unittest.TestCase):
    def test_edit_distance(self) -> None:
        for reference, transcript, expected in (
            ("kitten", "sitting", 3), ("", "ab", 2), ("ab", "", 2), ("ab", "ab", 0),
        ):
            self.assertEqual(edit_distance(reference, transcript), expected)

    def test_counts_word_and_character_errors(self) -> None:
        # One of three words is wrong by one letter; "the cat sat" has 11.
        self.assertEqual(count_errors("The cat sat.", "the cat sit"), (1, 3, 1, 11))
        self.assertEqual(count_errors("one two", ""), (2, 2, 7, 7))
        # Invented words count too, so a rate can pass 100%.
        self.assertEqual(count_errors("one", "one two three")[0], 2)
        with self.assertRaises(ValueError):
            count_errors("...", "words")

    def test_hindi_spelling_habits_are_not_errors_but_others_are(self) -> None:
        self.assertEqual(count_errors("फ़ोन करूँ।", "फोन करूं")[0], 0)
        self.assertEqual(count_errors("घर में डर", "गर में डर")[0], 1)

    def test_hinglish_words_may_use_either_script(self) -> None:
        spellings = {"help": "हेल्प", "office": "ऑफिस"}
        for transcript in ("office में help", "ऑफिस में हेल्प", "office में हेल्प"):
            self.assertEqual(
                count_errors("office में help", transcript, spellings)[0], 0
            )

    def test_hint_shares_no_english_word_with_the_evaluation_set(self) -> None:
        dataset = json.loads(
            (SYNTHETIC_AUDIO_DIR / "speech_evaluation_cases.json").read_text("utf-8")
        )
        self.assertFalse(set(dataset["english_words"]) & set(HINGLISH_PROMPT.split()))
        self.assertEqual(len(dataset["cases"]), 20)


if __name__ == "__main__":
    unittest.main()
