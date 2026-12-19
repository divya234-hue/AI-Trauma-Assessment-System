"""Training, saving and using the baseline. Models go to a temporary folder.

    python -m unittest discover -s ml/tests
"""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from ml.inference import predictor
from ml.inference.predictor import ModelError, load_model, predict_text
from ml.training import train_baseline
from ml.training.train_baseline import build_pipeline, train
from ml.utils.dataset_loader import load_config
from ml.utils.splitting import load_manifest, load_split


class BaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.directory = Path(directory.name)
        cls.config = load_config("baseline")
        cls.data = load_config("data")
        cls.rows = {name: load_split(name) for name in ("train", "validation")}
        cls.pipeline, cls.results = cls.fit()
        cls.path = train_baseline.save_model(
            cls.pipeline, {"model_name": "test-model"}, cls.directory
        )
        cls.model = load_model(cls.path)

    @classmethod
    def fit(cls):
        return train(
            cls.config, cls.rows["train"], cls.rows["validation"],
            cls.data["labels"], cls.data["positive_label"],
        )

    def texts(self, language=None):
        return [
            row["text"] for row in self.rows["validation"]
            if language in (None, row["language"])
        ]

    def test_pipeline_follows_the_config(self):
        config = {
            **self.config,
            "word_tfidf": {**self.config["word_tfidf"], "max_features": 50},
            "char_tfidf": {**self.config["char_tfidf"], "max_features": 60},
            "logistic_regression": {"class_weight": None, "max_iter": 500},
        }
        pipeline = build_pipeline(config, 1)
        pipeline.fit(
            [row["text"] for row in self.rows["train"]],
            [row["label"] for row in self.rows["train"]],
        )
        sizes = [
            len(part.vocabulary_)
            for _, part in pipeline.named_steps["features"].transformer_list
        ]
        self.assertEqual(sizes, [50, 60])
        self.assertIsNone(pipeline.named_steps["classifier"].class_weight)

        features = dict(self.pipeline.named_steps["features"].transformer_list)
        self.assertEqual(features["word"].ngram_range, (1, 2))
        self.assertEqual(features["char"].ngram_range, (2, 5))
        classifier = self.pipeline.named_steps["classifier"]
        self.assertEqual(classifier.class_weight, "balanced")
        self.assertEqual(classifier.random_state, 42)

    def test_best_validation_score_is_chosen(self):
        candidates = self.results["candidates"]
        best = max(item["macro_f1"] for item in candidates)
        first = next(item["C"] for item in candidates if item["macro_f1"] == best)
        self.assertEqual(self.results["chosen_C"], first)
        self.assertEqual(self.results["validation"]["macro_f1"], best)
        self.assertEqual(self.pipeline.named_steps["classifier"].alpha, 1 / first)

    def test_training_is_reproducible(self):
        again, results = self.fit()
        self.assertEqual(results, self.results)
        np.testing.assert_array_equal(
            again.predict_proba(self.texts()), self.pipeline.predict_proba(self.texts())
        )

    def test_saved_model_gives_the_same_predictions(self):
        np.testing.assert_array_equal(
            self.model.pipeline.predict_proba(self.texts()),
            self.pipeline.predict_proba(self.texts()),
        )

    def test_training_command_saves_metadata_without_the_test_split(self):
        used = []

        def record(name):
            used.append(name)
            return load_split(name)

        # The command prints a path relative to the project folder.
        with TemporaryDirectory(dir=train_baseline.MODELS_DIR) as name, patch.object(
            train_baseline, "load_split", record
        ), patch.object(
            train_baseline.save_model, "__defaults__", (Path(name),)
        ), patch("builtins.print"):
            train_baseline.main()
            model = load_model(Path(name) / f"{self.config['model_name']}.joblib")

        self.assertEqual(used, ["train", "validation"])
        metadata = model.metadata
        self.assertEqual(metadata["model_name"], self.config["model_name"])
        self.assertEqual(
            metadata["dataset_version"], load_manifest()["dataset_version"]
        )
        self.assertEqual(metadata["seed"], 42)
        self.assertEqual(metadata["training_config"], self.config)
        self.assertRegex(metadata["trained_at"], r"^\d{4}-\d\d-\d\dT.*\+00:00$")
        self.assertIs(metadata["synthetic_data"], True)
        self.assertEqual(metadata["results"], self.results)

    def test_missing_or_mismatched_model_is_refused(self):
        with self.assertRaisesRegex(ModelError, "train_baseline"):
            load_model(self.directory / "absent.joblib")
        broken = self.directory / "broken.joblib"
        broken.write_bytes(self.path.read_bytes() + b"x")
        broken.with_suffix(".json").write_bytes(
            self.path.with_suffix(".json").read_bytes()
        )
        with self.assertRaisesRegex(ModelError, "does not match"):
            load_model(broken)

    def test_prediction_output(self):
        result = predict_text("I don't feel safe at home.", self.model)
        self.assertEqual(
            set(result), {"label", "probabilities", "model_name", "message"}
        )
        self.assertEqual(result["model_name"], "test-model")
        self.assertEqual(set(result["probabilities"]), set(self.data["labels"]))
        self.assertAlmostEqual(sum(result["probabilities"].values()), 1)
        self.assertEqual(
            result["label"],
            max(result["probabilities"], key=result["probabilities"].get),
        )
        self.assertIsNone(result["message"])

    def test_default_model_is_loaded_once(self):
        predictor._default_model.cache_clear()
        self.addCleanup(predictor._default_model.cache_clear)
        with patch.object(predictor, "load_model", return_value=self.model) as load:
            predict_text("Help me")
            predict_text("Help me again")
        load.assert_called_once_with()

    def test_text_without_content_gets_no_label(self):
        for text in ("", "  \n\t", "\u200b", "漢字"):
            with self.subTest(ascii(text)):
                result = predict_text(text, self.model)
                self.assertIsNone(result["label"])
                self.assertIsNone(result["probabilities"])
                self.assertTrue(result["message"])
        with self.assertRaises(TypeError):
            predict_text(None, self.model)

    def test_hindi_and_hinglish(self):
        words = dict(self.pipeline.named_steps["features"].transformer_list)["word"]
        for negation in ("नहीं", "nahi", "not"):
            self.assertIn(negation, words.vocabulary_)
        self.assertIn("don't", words.build_analyzer()("I don't know"))
        for language in ("Hindi", "Hinglish"):
            for text in self.texts(language):
                self.assertIn(
                    predict_text(text, self.model)["label"], self.data["labels"]
                )
        # An invisible character or another apostrophe changes nothing.
        self.assertEqual(
            predict_text("मैं सुरक्षित नहीं हूँ", self.model),
            predict_text("मैं  सुरक्षित\u200bनहीं हूँ", self.model),
        )


if __name__ == "__main__":
    unittest.main()
