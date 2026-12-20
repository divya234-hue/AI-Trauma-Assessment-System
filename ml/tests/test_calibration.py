"""Calibration, abstention, the run log and the frozen version 4 test set.

    python -m unittest discover -s ml/tests
"""

import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.special import expit

from ml.training.fit_calibration import calibrate, calibration_path
from ml.training.prepare_test_v4 import TEST_DIR
from ml.utils import calibration as c
from ml.utils.dataset_loader import load_config
from ml.utils.run_log import log_run, read_runs
from ml.utils.splitting import load_manifest, load_split


def overconfident(count: int = 4000, seed: int = 0):
    """Labels drawn from known probabilities, and scores that exaggerate them."""
    source = np.random.default_rng(seed)
    logits = source.normal(0, 1.5, count)
    truth = source.random(count) < expit(logits)
    return truth, expit(3 * logits)


class CalibrationTests(unittest.TestCase):
    def test_temperature_finds_the_known_exaggeration_and_keeps_labels(self):
        truth, scores = overconfident()
        fitted = c.fit_calibration("temperature", truth, scores)
        self.assertAlmostEqual(fitted["slope"], 1 / 3, delta=0.04)
        after = c.apply_calibration(fitted, scores)
        np.testing.assert_array_equal(after >= 0.5, scores >= 0.5)
        before, now = (c.calibration_scores(truth, p, 10) for p in (scores, after))
        for name in before:
            self.assertLess(now[name], before[name])

    def test_platt_also_corrects_a_shift(self):
        truth, scores = overconfident()
        shifted = c.apply_calibration({"slope": 1, "intercept": 2}, scores)
        fitted = c.fit_calibration("platt", truth, shifted)
        self.assertAlmostEqual(fitted["intercept"], -2 / 3, delta=0.12)
        with self.assertRaises(ValueError):
            c.fit_calibration("magic", truth, scores)

    def test_none_changes_nothing_and_extreme_scores_stay_finite(self):
        values = [0.0, 0.2, 1.0]
        result = c.apply_calibration(c.fit_calibration("none", [], []), values)
        np.testing.assert_allclose(result, values, atol=1e-6)
        self.assertTrue(np.isfinite(c.log_loss([True, False, False], values)))

    def test_folds_keep_translations_together_and_are_repeatable(self):
        scenarios = [f"S{i // 3}" for i in range(30)]
        folds = c.make_folds(scenarios, 5, 42)
        np.testing.assert_array_equal(folds, c.make_folds(scenarios, 5, 42))
        self.assertEqual(len(set(zip(scenarios, folds))), len(set(scenarios)))
        self.assertEqual(set(folds), set(range(5)))

    def test_cross_fitting_never_uses_a_rows_own_fold(self):
        truth, scores = overconfident(200)
        folds = np.arange(200) % 2
        changed = truth.copy()
        changed[folds == 0] ^= True
        one = c.cross_fit("platt", truth, scores, folds)
        two = c.cross_fit("platt", changed, scores, folds)
        np.testing.assert_array_equal(one[folds == 0], two[folds == 0])

    def test_abstention_counts(self):
        truth, values = [True, True, False, False], [0.9, 0.6, 0.55, 0.1]
        result = c.selective_scores(truth, values, 0.8)
        self.assertEqual((result["kept_rows"], result["accuracy_when_kept"]), (2, 1.0))
        self.assertEqual(result["accuracy_when_uncertain"], 0.5)
        settings = {
            "thresholds": [0.5, 0.8], "target_accuracy": 0.95, "minimum_coverage": 0.5
        }
        self.assertEqual(c.choose_threshold(truth, values, settings)[0], 0.8)
        settings["minimum_coverage"] = 0.9
        self.assertEqual(c.choose_threshold(truth, values, settings)[0], 0.5)

    def test_reliability_covers_every_row(self):
        truth, scores = overconfident(500)
        table = c.reliability(truth, scores, 10)
        self.assertEqual(sum(item["rows"] for item in table), 500)
        self.assertTrue(all(item["mean_confidence"] >= 0.5 for item in table))

    def test_the_best_cross_fitted_method_is_chosen(self):
        truth, scores = overconfident(600)
        rows = [
            {"scenario_id": f"S{i}", "text": str(i), "label": "yes" if t else "no"}
            for i, t in enumerate(truth)
        ]
        result = calibrate(
            lambda texts: scores[[int(text) for text in texts]], rows, "yes",
            load_config("calibration"),
        )
        self.assertNotEqual(result["method"], "none")
        self.assertLess(result["slope"], 0.6)

    def test_saved_calibration_names_its_data_and_models(self):
        path = calibration_path()
        if not path.is_file():
            self.skipTest("calibration has not been fitted")
        saved = c.load_calibration(path)
        self.assertIn("validation", saved["fitted_on"])
        for model in saved["models"].values():
            self.assertEqual(len(model["model_sha256"]), 64)


class RunLogTests(unittest.TestCase):
    def test_runs_are_appended_with_checksums(self):
        with TemporaryDirectory() as folder:
            log, output = Path(folder, "log", "runs.jsonl"), Path(folder, "out.json")
            output.write_text("{}", encoding="utf-8")
            for seed in (1, 2):
                self.assertTrue(log_run("try", {"seed": seed}, {"f1": 1}, [output], log))
            runs = read_runs(log)
        self.assertEqual([run["seed"] for run in runs], [1, 2])
        self.assertEqual(len(runs[0]["outputs"][0]["sha256"]), 64)
        self.assertIn("python", runs[0]["versions"])

    def test_a_failure_to_record_never_stops_an_experiment(self):
        with TemporaryDirectory() as folder, self.assertLogs(level="WARNING"):
            # The folder itself cannot be opened as a file.
            self.assertFalse(log_run("try", {}, {}, [], Path(folder)))


class FrozenTestSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_split("test", TEST_DIR)

    def test_content_is_frozen(self):
        # Recorded before any calibration was fitted.
        manifest = load_manifest(TEST_DIR)
        self.assertEqual(manifest["dataset_fingerprint"], "2d0470fb416559d3")
        self.assertEqual(manifest["compared_with_rows"], 1500)

    def test_balance_and_contrast_pairs(self):
        counts = Counter((row["language"], row["label"]) for row in self.rows)
        self.assertEqual(set(counts.values()), {20})
        self.assertEqual(len(counts), 6)


if __name__ == "__main__":
    unittest.main()
