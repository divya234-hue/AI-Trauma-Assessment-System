"""The fresh test set of the transformer experiment. Needs no transformer.

    python -m unittest discover -s ml/tests
"""

import unittest
from collections import Counter

from ai_engine.nlp.text_preprocessing import NEGATIONS, tokenize_text
from ml.training.prepare_test_v3 import TEST_DIR, build_v3
from ml.utils.splitting import load_manifest, load_split


class FinalTestSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_split("test", TEST_DIR)

    def test_content_is_frozen_and_isolated(self):
        # Recorded before any transformer was trained. A changed test set needs a
        # new version. Building also fails if a sentence resembles other data.
        rows, details = build_v3()
        manifest = load_manifest(TEST_DIR)
        self.assertEqual(manifest["dataset_fingerprint"], "e83674b1de382045")
        self.assertEqual(rows, self.rows)
        self.assertEqual({name: manifest[name] for name in details}, details)
        self.assertEqual(manifest["compared_with_rows"], 1350)
        self.assertIs(manifest["synthetic"], True)
        self.assertIn("not reviewed by experts", manifest["note"])

    def test_balance(self):
        counts, negated = Counter(), Counter()
        for row in self.rows:
            key = row["language"], row["label"]
            counts[key] += 1
            negated[key] += bool(NEGATIONS & set(tokenize_text(row["text"])))
        self.assertEqual(len(counts), 6)
        self.assertEqual(set(counts.values()), {25})
        self.assertEqual(set(negated.values()), {8})

    def test_contrast_pairs_have_both_labels(self):
        labels = {}
        for row in self.rows:
            if row["scenario_id"].startswith("T3-X"):
                labels.setdefault((row["scenario_id"], row["language"]), []).append(
                    row["label"]
                )
        self.assertEqual(len(labels), 36)
        self.assertTrue(all(len(set(pair)) == 2 for pair in labels.values()))


if __name__ == "__main__":
    unittest.main()
