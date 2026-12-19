"""Error analysis. A small model is trained in a temporary folder.

    python -m unittest discover -s ml/tests
"""

import csv
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from ml.evaluation import analyze_errors
from ml.evaluation.analyze_errors import (
    Words,
    analyze,
    categorize,
    distress_probabilities,
    write_reports,
)
from ml.inference.predictor import load_model
from ml.training.train_baseline import save_model, train
from ml.utils.dataset_loader import DatasetError, load_config
from ml.utils.splitting import load_manifest, load_split


class ErrorAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.directory = Path(directory.name)
        data = load_config("data")
        cls.positive = data["positive_label"]
        cls.train_rows = load_split("train")
        cls.rows = load_split("validation")
        pipeline, cls.training_results = train(
            load_config("baseline"), cls.train_rows, cls.rows,
            data["labels"], cls.positive,
        )
        cls.model_path = save_model(
            pipeline,
            {
                "model_name": "test-model",
                "dataset_version": data["dataset_version"],
                "dataset_fingerprint": load_manifest()["dataset_fingerprint"],
                "labels": data["labels"],
                "positive_label": cls.positive,
            },
            cls.directory,
        )
        cls.model = load_model(cls.model_path)
        cls.result = analyze(cls.model, cls.rows, cls.train_rows)
        cls.paths = write_reports(cls.result, cls.directory / "reports")

    def read(self, name):
        path = self.directory / "reports" / name
        with path.open(encoding="utf-8-sig", newline="") as file:
            return list(csv.DictReader(file))

    def test_error_categories(self):
        cases = {
            ("yes", "yes"): "correct", ("no", "no"): "correct",
            ("no", "yes"): "false_positive", ("yes", "no"): "false_negative",
        }
        for (actual, predicted), expected in cases.items():
            self.assertEqual(categorize(actual, predicted, "yes"), expected)

    def test_results_agree_with_training(self):
        total = self.result["measures"]["All"]
        saved = self.training_results["validation"]
        self.assertEqual(round(total["accuracy"], 4), saved["accuracy"])
        self.assertEqual(round(total["macro_f1"], 4), saved["macro_f1"])
        self.assertEqual(
            self.result["confusion"]["All"], saved["confusion_matrix"]["counts"]
        )

    def test_languages_add_up_to_the_total(self):
        measures = self.result["measures"]
        self.assertEqual(set(measures), {"All", "English", "Hindi", "Hinglish"})
        for key in ("rows", "correct", "false_positives", "false_negatives"):
            parts = sum(m[key] for name, m in measures.items() if name != "All")
            self.assertEqual(parts, measures["All"][key])
        for values in measures.values():
            self.assertLessEqual(values["accuracy_low"], values["accuracy"])
            self.assertGreaterEqual(values["accuracy_high"], values["accuracy"])

    def test_predictions_file_has_every_validation_row(self):
        saved = self.read("predictions.csv")
        self.assertEqual(
            [(r["text"], r["actual_label"], r["language"]) for r in saved],
            [(r["text"], r["label"], r["language"]) for r in self.rows],
        )
        for row in saved:
            self.assertEqual(
                row["error_category"],
                categorize(row["actual_label"], row["predicted_label"], self.positive),
            )
            self.assertGreaterEqual(float(row["prediction_probability"]), 0.5)
        counts = Counter(row["error_category"] for row in saved)
        self.assertEqual(
            counts["false_positive"], self.result["measures"]["All"]["false_positives"]
        )

    def test_every_report_is_marked_synthetic(self):
        self.assertEqual(len(self.paths), 6)
        for path in self.paths:
            if path.suffix == ".csv":
                rows = self.read(path.name)
                self.assertEqual({row["data"] for row in rows}, {"synthetic"}, path.name)
        summary = (self.directory / "reports" / "summary.md").read_text(encoding="utf-8")
        self.assertIn("All data is synthetic", summary)

    def test_words_are_removed_whole(self):
        words = Words(self.model)
        self.assertEqual(words.remove("I am NOT nothing.", {"not"}), "I am nothing.")
        self.assertEqual(words.remove("मैं सुरक्षित नहीं हूँ", {"नहीं"}), "मैं सुरक्षित हूँ")
        self.assertEqual(words.find("I don't know"), ["i", "don't", "know"])

    def test_word_effect_is_the_change_after_removal(self):
        record = next(r for r in self.result["records"] if "नहीं" in r["words"])
        text = record["text"].replace("नहीं", "")
        [without] = distress_probabilities(self.model, [text], self.positive)
        self.assertAlmostEqual(
            record["effects"]["नहीं"], record["distress_probability"] - without
        )

    def test_word_groups_are_counted_by_true_label(self):
        counts = self.result["groups"]["negation"]["validation"]
        for key, is_positive in (("distress", True), ("other", False)):
            expected = sum(
                (r["label"] == self.positive) == is_positive
                and bool(analyze_errors.NEGATIONS & set(r["words"]))
                for r in self.result["records"]
            )
            self.assertEqual(counts[key]["with_word"], expected)

    def test_command_leaves_the_model_alone_and_skips_the_test_split(self):
        used = []

        def record(name):
            used.append(name)
            return load_split(name)

        before = self.model_path.read_bytes()
        with patch.object(analyze_errors, "load_split", record), patch.object(
            analyze_errors, "load_model", lambda: load_model(self.model_path)
        ), patch.object(
            analyze_errors, "write_reports", return_value=[]
        ) as write, patch("builtins.print"):
            analyze_errors.main()
        self.assertEqual(sorted(used), ["train", "validation"])
        self.assertEqual(self.model_path.read_bytes(), before)
        # Same input, same result.
        self.assertEqual(write.call_args.args[0], self.result)

    def test_model_from_other_data_is_refused(self):
        other = {"dataset_fingerprint": "different"}
        with patch.object(
            analyze_errors, "load_model", return_value=self.model
        ), patch.object(analyze_errors, "load_manifest", return_value=other):
            with self.assertRaisesRegex(DatasetError, "different dataset"):
                analyze_errors.main()


if __name__ == "__main__":
    unittest.main()
