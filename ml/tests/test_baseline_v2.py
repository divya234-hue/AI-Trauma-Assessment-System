"""Version 2 baseline, its independent test set and its evaluation.

Models are trained into temporary folders.

    python -m unittest discover -s ml/tests
"""

import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from ai_engine.nlp.text_preprocessing import NEGATIONS, tokenize_text
from ml.evaluation.evaluate_baseline_v2 import (
    compare,
    evaluate,
    pairs_solved,
    write_reports,
)
from ml.inference.predictor import ModelError, load_model, predict_text
from ml.training import prepare_test_v2, train_baseline_v2
from ml.training.prepare_data_v2 import SPLITS_DIR
from ml.training.prepare_test_v2 import TEST_DIR, check_isolated
from ml.training.train_baseline import MODELS_DIR, save_model, train
from ml.utils.dataset_loader import DatasetError, load_config
from ml.utils.splitting import SPLIT_NAMES, load_manifest, load_split


DISTRESS, OTHER = "distress_indicator", "no_distress_indicator"
NAME = "baseline-v2-tfidf-logreg.joblib"


def files_in(directory):
    return {path.name: path.read_bytes() for path in directory.iterdir() if path.is_file()}


class IndependentTestSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_split("test", TEST_DIR)
        cls.others = [row for name in SPLIT_NAMES for row in load_split(name)] + [
            row for name in ("train", "validation")
            for row in load_split(name, SPLITS_DIR)
            if row["scenario_id"].startswith("V2-")
        ]

    def test_content_is_frozen_and_documented(self):
        # Recorded before the version 2 model was trained. Do not update it to
        # improve a score; a changed test set needs a new version.
        manifest = load_manifest(TEST_DIR)
        self.assertEqual(manifest["dataset_fingerprint"], "4b9ea6debeff5091")
        self.assertIs(manifest["synthetic"], True)
        self.assertIn("not reviewed by experts", manifest["note"])
        self.assertIn("Final evaluation only", manifest["purpose"])
        rows, details = prepare_test_v2.build()
        self.assertEqual(rows, self.rows)
        self.assertEqual({name: manifest[name] for name in details}, details)

    def test_labels_and_negation_are_balanced_in_each_language(self):
        counts = Counter((row["language"], row["label"]) for row in self.rows)
        negated = Counter(
            (row["language"], row["label"]) for row in self.rows
            if NEGATIONS & set(tokenize_text(row["text"]))
        )
        self.assertEqual(len(counts), 6)
        self.assertEqual(set(counts.values()), {25})
        self.assertEqual(set(negated.values()), {9})
        self.assertEqual(len(negated), 6)

    def test_nothing_is_shared_with_other_data(self):
        check_isolated(self.rows, self.others, 0.85)
        self.assertFalse(
            {row["scenario_id"] for row in self.rows}
            & {row["scenario_id"] for row in self.others}
        )

    def test_copied_sentences_are_refused(self):
        copied = {**self.others[0], "scenario_id": "T2-Z001"}
        with self.assertRaisesRegex(DatasetError, "too similar"):
            check_isolated([*self.rows, copied], self.others, 0.85)
        with self.assertRaisesRegex(DatasetError, "must start with"):
            check_isolated([self.others[0]], self.others[1:], 0.85)


class BaselineV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = TemporaryDirectory(dir=MODELS_DIR)
        cls.addClassCleanup(directory.cleanup)
        cls.directory = Path(directory.name)
        cls.before = files_in(MODELS_DIR)
        cls.used = []

        def record(name, source):
            cls.used.append((name, source))
            return load_split(name, source)

        with patch.object(train_baseline_v2, "load_split", record), patch(
            "builtins.print"
        ):
            train_baseline_v2.main(cls.directory / "first")
        cls.after = files_in(MODELS_DIR)
        cls.model = load_model(cls.directory / "first" / NAME)
        cls.rows = load_split("test", TEST_DIR)

        config, data = load_config("baseline"), load_config("data")
        cls.train_1 = load_split("train")
        pipeline, _ = train(
            {**config, "c_candidates": [0.1]}, cls.train_1, load_split("validation"),
            data["labels"], data["positive_label"],
        )
        cls.model_1 = load_model(save_model(
            pipeline,
            {"model_name": "version-1", "dataset_version": "v1",
             "labels": data["labels"], "positive_label": data["positive_label"]},
            cls.directory / "version_1",
        ))
        cls.result = evaluate(
            cls.model_1, cls.model, {"independent_test": cls.rows},
            cls.train_1, load_split("train", SPLITS_DIR),
        )["independent_test"]

    def test_only_version_2_train_and_validation_are_used(self):
        self.assertEqual(
            self.used, [("train", SPLITS_DIR), ("validation", SPLITS_DIR)]
        )

    def test_version_1_model_folder_is_untouched(self):
        self.assertEqual(self.after, self.before)
        self.assertEqual(train_baseline_v2.model_path().parent.name, "baseline_v2")
        self.assertNotEqual(train_baseline_v2.MODEL_DIR, MODELS_DIR)

    def test_settings_match_version_1(self):
        first, second = load_config("baseline"), load_config("baseline_v2")
        self.assertNotEqual(first.pop("model_name"), second.pop("model_name"))
        self.assertEqual(first, second)

    def test_metadata(self):
        metadata = self.model.metadata
        self.assertEqual(metadata["model_name"], "baseline-v2-tfidf-logreg")
        self.assertEqual(metadata["dataset_version"], "synthetic-distress-v2")
        self.assertEqual(
            metadata["dataset_fingerprint"],
            load_manifest(SPLITS_DIR)["dataset_fingerprint"],
        )
        self.assertEqual(metadata["seed"], 42)
        self.assertIs(metadata["synthetic_data"], True)
        self.assertEqual(metadata["results"]["train"]["rows"], 870)
        self.assertEqual(metadata["results"]["validation"]["rows"], 240)
        best = max(item["macro_f1"] for item in metadata["results"]["candidates"])
        self.assertEqual(metadata["results"]["validation"]["macro_f1"], best)

    def test_training_is_reproducible(self):
        with patch("builtins.print"):
            train_baseline_v2.main(self.directory / "second")
        again = load_model(self.directory / "second" / NAME)
        texts = [row["text"] for row in self.rows]
        np.testing.assert_array_equal(
            again.pipeline.predict_proba(texts), self.model.pipeline.predict_proba(texts)
        )
        self.assertEqual(again.metadata["results"], self.model.metadata["results"])

    def test_loading_checks_the_file(self):
        path = self.directory / "damaged" / NAME
        path.parent.mkdir()
        source = self.directory / "first" / NAME
        path.write_bytes(source.read_bytes() + b"x")
        path.with_suffix(".json").write_bytes(source.with_suffix(".json").read_bytes())
        with self.assertRaisesRegex(ModelError, "does not match"):
            load_model(path)

    def test_inference(self):
        for text in (
            "I don't feel safe at home.", "मुझे घर में डर लगता है।", "Main theek hoon.",
        ):
            result = predict_text(text, self.model)
            self.assertIn(result["label"], (DISTRESS, OTHER))
            self.assertAlmostEqual(sum(result["probabilities"].values()), 1)
            self.assertEqual(result["model_name"], "baseline-v2-tfidf-logreg")
        self.assertIsNone(predict_text("  ", self.model)["label"])

    def test_metrics_follow_from_the_confusion_matrix(self):
        scores = self.result["version_2"]["metrics"]
        (kept, false_positive), (false_negative, found) = scores["confusion_matrix"]["counts"]
        self.assertEqual(scores["confusion_matrix"]["labels"], [OTHER, DISTRESS])
        precision = found / (found + false_positive)
        recall = found / (found + false_negative)
        f1 = 2 * precision * recall / (precision + recall)
        other_f1 = 2 * kept / (2 * kept + false_positive + false_negative)
        self.assertAlmostEqual(scores["accuracy"], (kept + found) / 150)
        self.assertAlmostEqual(scores["distress_precision"], precision)
        self.assertAlmostEqual(scores["distress_recall"], recall)
        self.assertAlmostEqual(scores["macro_f1"], (f1 + other_f1) / 2)
        self.assertAlmostEqual(scores["weighted_f1"], (f1 + other_f1) / 2)
        self.assertEqual(scores["false_positives"], false_positive)
        self.assertEqual(scores["false_negatives"], false_negative)

    def test_negation_groups_cover_every_row(self):
        groups = self.result["version_2"]["subgroups"]
        parts = [
            groups[f"{label}, {found}"] for label in ("distress", "no distress")
            for found in ("with negation", "without negation")
        ]
        self.assertEqual([part["rows"] for part in parts], [27, 48, 27, 48])
        correct = self.result["version_2"]["metrics"]["correct"]
        self.assertEqual(sum(part["correct"] for part in parts), correct)

    def test_reports_are_marked_synthetic(self):
        with TemporaryDirectory() as name:
            paths = write_reports(
                {"validation": self.result, "independent_test": self.result}, Path(name)
            )
            self.assertEqual(len(paths), 12)
            for path in paths:
                self.assertIn("synthetic", path.read_text(encoding="utf-8-sig"), path)


class ComparisonTests(unittest.TestCase):
    def records(self, hits):
        return [
            {"text": str(i), "label": "a", "scenario_id": f"V2-X{i // 2:03}",
             "language": "English", "category": "correct" if hit else "false_positive",
             "predicted": "a" if hit else "b"}
            for i, hit in enumerate(hits)
        ]

    def test_counts_and_difference(self):
        result = compare(self.records([1, 1, 0, 0]), self.records([1, 0, 1, 1]))
        self.assertEqual(
            [result[k] for k in ("both_correct", "only_first_correct",
                                 "only_second_correct", "both_wrong")], [1, 1, 2, 0],
        )
        self.assertAlmostEqual(result["accuracy_difference"], 0.25)
        self.assertLessEqual(result["difference_low"], 0.25)
        self.assertGreaterEqual(result["difference_high"], 0.25)

    def test_different_rows_are_refused(self):
        with self.assertRaisesRegex(DatasetError, "identical rows"):
            compare(self.records([1, 1]), self.records([1, 1, 1]))

    def test_contrast_pairs_need_both_sentences(self):
        self.assertEqual(
            pairs_solved(self.records([1, 1, 1, 0])),
            {"pairs": 2, "both_correct": 1, "same_label_for_both": 1},
        )


if __name__ == "__main__":
    unittest.main()
