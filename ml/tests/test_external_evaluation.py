"""Evaluation on external sentences, with stand-ins for both models.

Needs PyTorch only because it shares code with the transformer evaluation.
No model is loaded and nothing is downloaded.
"""

import os
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

if find_spec("torch") is None or find_spec("transformers") is None:
    raise unittest.SkipTest("PyTorch and Transformers are not in this environment")

os.environ["HF_HUB_OFFLINE"] = "1"

import numpy as np

from ml.evaluation.evaluate_external import evaluate, write_reports
from ml.utils.dataset_loader import DatasetError


LABELS = ["no_distress_indicator", "distress_indicator"]
ROWS = [
    {"scenario_id": f"EXT-{i:04}", "text": text, "language": language,
     "label": LABELS[label]}
    for i, (text, language, label) in enumerate([
        ("The landlord hides my letters.", "English", 1),
        ("The kettle is not boiling yet.", "English", 0),
        ("वह मुझे कमरे में बंद कर देता है।", "Hindi", 1),
        ("Woh mujhe roz dhamki deta hai.", "Hinglish", 1),
    ], 1)
]


def always_distress(texts):
    return np.array([[0.2, 0.8]] * len(texts))


def perfect(texts):
    return np.array([[row["label"] == label for label in LABELS] for row in ROWS], float)


class ExternalEvaluationTests(unittest.TestCase):
    def test_scores_and_reports(self):
        # Hindi and Hinglish have one label only, which must not stop anything.
        result = evaluate(
            {"baseline_v2": perfect, "transformer": always_distress},
            ROWS, LABELS, LABELS[1],
        )
        scores = result["transformer"]
        self.assertEqual(scores["metrics"]["accuracy"], 0.75)
        self.assertEqual(scores["groups"]["English"], {"rows": 2, "correct": 1})
        self.assertEqual(scores["groups"]["With negation"], {"rows": 1, "correct": 0})
        self.assertEqual([e["sample_id"] for e in scores["errors"]], ["EXT-0002"])
        self.assertEqual(result["comparison"]["only_first_correct"], 1)
        manifest = {"note": "Fictional.", "dataset_version": "test", "rejected": 0,
                    "labels": {"ambiguous": 2}}
        with TemporaryDirectory() as directory:
            for path in write_reports(result, manifest, Path(directory)):
                text = path.read_text("utf-8")
                self.assertIn("EXT-0002", text)
                self.assertNotIn("kettle", text)
            self.assertIn(
                "do not show clinical or real-world accuracy",
                (Path(directory) / "evaluation.md").read_text("utf-8"),
            )

    def test_both_labels_are_needed(self):
        with self.assertRaises(DatasetError):
            evaluate({}, ROWS[2:], LABELS, LABELS[1])


if __name__ == "__main__":
    unittest.main()
