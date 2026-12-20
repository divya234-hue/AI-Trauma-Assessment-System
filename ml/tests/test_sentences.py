"""Sentence predictions for the app, the registry and repeatable MuRIL inference.

    python -m unittest discover -s ml/tests
"""

import json
import unittest

from ml.evaluation.build_registry import REGISTRY, build
from ml.inference.predictor import ModelError
from ml.inference.sentences import MAX_EXPLAINED_SENTENCES, predict_sentences
from ml.training.prepare_data_v2 import SPLITS_DIR
from ml.utils.models import load_baseline, load_transformer
from ml.utils.splitting import load_split


SETTINGS = {"slope": 1.0, "intercept": 0.0, "uncertain_below": 0.8}


def fake(texts):
    """"scared" matters a little, "unsafe" a lot; "???" is unknown."""
    return [
        None if text == "???"
        else 0.1 + 0.4 * ("scared" in text) + 0.45 * ("unsafe" in text)
        for text in texts
    ]


class SentencePredictionTests(unittest.TestCase):
    def test_labels_follow_the_threshold(self):
        results = predict_sentences(
            ["fine today", "I am scared", "scared and unsafe", "???"], fake, SETTINGS
        )
        self.assertEqual([r["label"] for r in results], [
            "no_distress_wording", "uncertain", "distress_wording", "not_recognized"
        ])
        self.assertIsNone(results[3]["probability"])

    def test_words_are_ordered_by_their_effect(self):
        result = predict_sentences(["scared and unsafe"], fake, SETTINGS)[0]
        self.assertEqual([w["word"] for w in result["words"]], ["unsafe", "scared"])
        self.assertAlmostEqual(result["words"][0]["effect"], 0.45)

    def test_explanations_are_limited(self):
        results = predict_sentences(["I am scared"] * 15, fake, SETTINGS)
        self.assertEqual(
            sum(r["explained"] for r in results), MAX_EXPLAINED_SENTENCES
        )
        self.assertEqual(predict_sentences([], fake, SETTINGS), [])


class TrainedModelTests(unittest.TestCase):
    def check(self, load):
        try:
            model = load()
        except (ModelError, ImportError) as error:
            self.skipTest(str(error))
        texts = [row["text"] for row in load_split("validation", SPLITS_DIR)][:24]
        first = model.predict_known(texts)
        self.assertEqual(first, model.predict_known(texts))
        # Neighbours in a batch must not matter by more than rounding.
        for text, value in zip(texts, first):
            self.assertAlmostEqual(model.predict_known([text])[0], value, places=4)
        self.assertEqual(model.predict_known(["", "  "]), [None, None])

    def test_baseline_is_repeatable(self):
        self.check(load_baseline)

    def test_muril_is_repeatable(self):
        self.check(load_transformer)


class RegistryTests(unittest.TestCase):
    def test_registry_is_up_to_date_with_the_reports(self):
        saved = json.loads(REGISTRY.read_text(encoding="utf-8"))
        current = build()
        for part in ("models", "datasets", "evaluations", "calibration"):
            with self.subTest(part):
                self.assertEqual(saved[part], current[part])

    def test_every_evaluation_names_its_source(self):
        for item in build()["evaluations"]:
            self.assertTrue(item["used_up"])
            self.assertTrue(item["report"].startswith("ml/reports/"))


if __name__ == "__main__":
    unittest.main()
