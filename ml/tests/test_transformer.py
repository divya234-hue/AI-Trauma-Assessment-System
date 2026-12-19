"""Transformer training, checkpoints and inference, without any download.

A tiny model with random weights stands in for the real one, so these tests
check the code and not the quality of a model. They need PyTorch, which is in the
separate environment described in docs/ml-transformer-experiment.md:

    .venv-ml/Scripts/python.exe -m unittest discover -s ml/tests
"""

import os
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

if find_spec("torch") is None or find_spec("transformers") is None:
    raise unittest.SkipTest("PyTorch and Transformers are not in this environment")

# Any attempt to download something becomes an error.
os.environ["HF_HUB_OFFLINE"] = "1"

import ml.utils.transformer_setup  # noqa: F401  (must come before torch)
import numpy as np
import torch
from transformers import BertConfig, BertForSequenceClassification, BertTokenizer

from ai_engine.nlp.text_preprocessing import tokenize_text
from ml.evaluation import evaluate_transformer
from ml.inference.predictor import ModelError
from ml.inference.transformer_predictor import load_transformer, predict_text
from ml.training import train_transformer
from ml.training.prepare_data_v2 import SPLITS_DIR
from ml.training.train_transformer import (
    batches,
    fit,
    predict_probabilities,
    save_metadata,
    set_seed,
    tokenize,
)
from ml.utils.dataset_loader import load_config
from ml.utils.splitting import load_split


LABELS = ["no_distress_indicator", "distress_indicator"]
SETTINGS = {
    **load_config("transformer")["training"],
    "batch_size": 8, "gradient_accumulation_steps": 2, "max_epochs": 4,
    "early_stopping_patience": 2,
}


class TransformerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.addClassCleanup(torch.use_deterministic_algorithms, False)
        cls.directory = Path(directory.name)
        cls.train_rows = load_split("train", SPLITS_DIR)[:96]
        cls.validation_rows = load_split("validation", SPLITS_DIR)[:48]
        words = sorted({
            word for row in cls.train_rows for word in tokenize_text(row["text"])
        })
        vocabulary = directory.name + "/vocab.txt"
        Path(vocabulary).write_text(
            "\n".join(["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "'", *words]),
            encoding="utf-8",
        )
        cls.tokenizer = BertTokenizer(
            vocab=vocabulary, do_lower_case=True, strip_accents=False
        )
        cls.model, cls.result = cls.train("first")
        save_metadata(cls.directory / "first", {
            "model_name": "tiny-test-model", "labels": LABELS,
            "positive_label": LABELS[1], "max_length": 64,
        })
        cls.loaded = load_transformer(cls.directory / "first", device="cpu")

    @classmethod
    def train(cls, name, **changes):
        set_seed(42)
        model = BertForSequenceClassification(BertConfig(
            vocab_size=len(cls.tokenizer), hidden_size=32, num_hidden_layers=2,
            num_attention_heads=2, intermediate_size=64, max_position_embeddings=64,
            id2label=dict(enumerate(LABELS)), attn_implementation="eager",
        ))
        result = fit(
            model, cls.tokenizer, cls.train_rows, cls.validation_rows, LABELS,
            {**SETTINGS, **changes}, 0.001, 42, cls.directory / name,
        )
        return model, result

    def test_tokenization(self):
        texts = ["मुझे भूख नहीं है", "Main theek hoon", "I am\u200bnot hungry"]
        inputs = tokenize(self.tokenizer, texts, 64)
        self.assertEqual(inputs["input_ids"].shape, inputs["attention_mask"].shape)
        self.assertEqual(len(inputs["input_ids"]), 3)
        # Cleaned like the baseline: the invisible space separates two words.
        pieces = self.tokenizer.convert_ids_to_tokens(inputs["input_ids"][2].tolist())
        self.assertIn("not", pieces)
        self.assertIn("नहीं", self.tokenizer.tokenize(texts[0]))
        self.assertEqual(tokenize(self.tokenizer, ["am " * 99], 16)["input_ids"].shape[1], 16)

    def test_code_from_other_repositories_is_switched_off(self):
        self.assertEqual(os.environ["USE_HUB_KERNELS"], "NO")
        self.assertFalse(self.model.use_kernels)

    def test_batches_cover_every_row_once(self):
        shuffled = list(batches(10, 4, seed=1))
        self.assertEqual([len(batch) for batch in shuffled], [4, 4, 2])
        self.assertEqual(sorted(sum(shuffled, [])), list(range(10)))
        self.assertEqual(shuffled, list(batches(10, 4, seed=1)))
        self.assertNotEqual(shuffled, list(batches(10, 4, seed=2)))

    def test_training_lowers_the_loss(self):
        history = self.result["history"]
        self.assertLess(history[-1]["train_loss"], history[0]["train_loss"])
        self.assertEqual(
            self.result["best"]["validation_macro_f1"],
            max(item["validation_macro_f1"] for item in history),
        )

    def test_training_is_reproducible(self):
        _, again = self.train("second")
        self.assertEqual(again["history"], self.result["history"])
        texts = [row["text"] for row in self.validation_rows]
        one, two = (
            load_weights(self.directory / name) for name in ("first", "second")
        )
        np.testing.assert_array_equal(
            predict_probabilities(one, self.tokenizer, texts, 64),
            predict_probabilities(two, self.tokenizer, texts, 64),
        )

    def test_accumulated_batches_equal_one_large_batch(self):
        # Without dropout, 2 batches of 8 must give the same step as 1 of 16.
        changes = {"max_epochs": 1, "max_gradient_norm": 1e9}
        with patch.object(torch.nn.functional, "dropout", lambda x, *a, **k: x):
            small, _ = self.train("small", **changes)
            large, _ = self.train(
                "large", batch_size=16, gradient_accumulation_steps=1, **changes
            )
        for one, two in zip(small.parameters(), large.parameters()):
            torch.testing.assert_close(one, two, atol=1e-4, rtol=1e-3)

    def test_early_stopping_keeps_the_best_epoch(self):
        scores = iter([0.5, 0.8, 0.7, 0.8, 0.9])

        def fake(*_):
            return {"validation_accuracy": 0.0, "validation_loss": 0.0,
                    "validation_macro_f1": next(scores)}

        with patch.object(train_transformer, "validate", fake), patch.object(
            BertForSequenceClassification, "save_pretrained"
        ) as save:
            _, result = self.train("stopped", max_epochs=5)
        # Epoch 4 only equals the best, so two epochs passed without progress.
        self.assertEqual(result["best"]["epoch"], 2)
        self.assertEqual(result["epochs_run"], 4)
        self.assertTrue(result["stopped_early"])
        self.assertEqual(save.call_count, 2)

    def test_checkpoint_gives_the_recorded_validation_score(self):
        scores = train_transformer.validate(
            self.loaded.model, self.tokenizer, self.validation_rows, LABELS, SETTINGS
        )
        for name, value in scores.items():
            self.assertAlmostEqual(value, self.result["best"][name], places=5)

    def test_missing_or_changed_checkpoint_is_refused(self):
        with self.assertRaisesRegex(ModelError, "No trained transformer"):
            load_transformer(self.directory / "absent")
        broken = self.directory / "broken"
        broken.mkdir()
        for path in (self.directory / "first").iterdir():
            (broken / path.name).write_bytes(path.read_bytes())
        with (broken / "model.safetensors").open("ab") as file:
            file.write(b"x")
        with self.assertRaisesRegex(ModelError, "does not match"):
            load_transformer(broken)

    def test_prediction_output(self):
        for text in ("I am not hungry.", "मुझे भूख नहीं है।", "Mujhe bhookh nahi hai."):
            result = predict_text(text, self.loaded)
            self.assertEqual(
                set(result), {"label", "probabilities", "model_name", "message"}
            )
            self.assertEqual(result["model_name"], "tiny-test-model")
            self.assertEqual(set(result["probabilities"]), set(LABELS))
            self.assertAlmostEqual(sum(result["probabilities"].values()), 1)
            self.assertEqual(
                result["label"],
                max(result["probabilities"], key=result["probabilities"].get),
            )

    def test_text_without_content_gets_no_label(self):
        for text in ("", " \n", "\u200b", "漢字"):
            result = predict_text(text, self.loaded)
            self.assertIsNone(result["label"], ascii(text))
            self.assertTrue(result["message"])
        with self.assertRaises(TypeError):
            predict_text(None, self.loaded)

    def test_batch_size_does_not_change_predictions(self):
        texts = [row["text"] for row in self.validation_rows]
        np.testing.assert_allclose(
            self.loaded.predict_proba(texts, batch_size=1),
            self.loaded.predict_proba(texts, batch_size=48), atol=1e-5,
        )

    def test_evaluation_compares_identical_rows(self):
        rows = self.validation_rows
        perfect = np.array(
            [[row["label"] == label for label in LABELS] for row in rows], dtype=float
        )
        result = evaluate_transformer.evaluate(
            {"baseline_v2": self.loaded.predict_proba, "transformer": lambda _: perfect},
            {"final_test": rows}, LABELS, LABELS[1],
        )
        scores = result["final_test"]
        self.assertEqual(scores["transformer"]["metrics"]["accuracy"], 1)
        self.assertEqual(scores["transformer"]["metrics"]["macro_f1"], 1)
        self.assertEqual(scores["comparison"]["only_first_correct"], 0)
        self.assertEqual(
            scores["comparison"]["only_second_correct"],
            len(rows) - scores["baseline_v2"]["metrics"]["correct"],
        )
        paths = evaluate_transformer.write_reports(
            result, "tiny", self.directory / "reports"
        )
        for path in paths:
            self.assertIn("synthetic", path.read_text(encoding="utf-8-sig"))

    def test_training_command_never_reads_a_test_set(self):
        used = []

        def stop_after_loading(name, directory):
            used.append((name, directory))
            return []

        with patch.object(train_transformer, "load_split", stop_after_loading), patch(
            "builtins.print"
        ), patch.object(
            train_transformer, "run", side_effect=InterruptedError
        ), self.assertRaises(InterruptedError):
            train_transformer.main()
        self.assertEqual(used, [("train", SPLITS_DIR), ("validation", SPLITS_DIR)])


def load_weights(directory):
    return BertForSequenceClassification.from_pretrained(
        directory, local_files_only=True, attn_implementation="eager"
    ).eval()


if __name__ == "__main__":
    unittest.main()
