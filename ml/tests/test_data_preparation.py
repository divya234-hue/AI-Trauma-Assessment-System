"""Dataset loading, text cleaning and splitting. No model is involved.

    python -m unittest discover -s ml/tests
"""

import json
import re
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from ml.training.prepare_data import REPORT_PATH
from ml.utils.dataset_loader import (
    PROJECT_ROOT,
    DatasetError,
    describe,
    fingerprint,
    load_config,
    load_dataset,
)
from ml.utils.preprocessing import clean_text
from ml.utils.splitting import (
    find_groups,
    load_manifest,
    load_split,
    save_splits,
    split_rows,
)


LABELS = ["no", "yes"]
LANGUAGES = ["English", "Hindi"]


def make_row(text, scenario, label="yes", language="English"):
    return {
        "text": text, "scenario_id": scenario, "label": label, "language": language
    }


class CleanTextTests(unittest.TestCase):
    def test_negations_and_punctuation_stay(self):
        for text in (
            "I am NOT safe!", "I don't feel safe.", "मैं सुरक्षित नहीं हूँ।",
            "Main safe nahi hoon, mat aana.",
        ):
            self.assertEqual(clean_text(text), text)

    def test_invisible_separators_do_not_join_words(self):
        for separator in ("\u200b", "\x00", "\x07", "\u00a0", "\n"):
            self.assertEqual(clean_text(f"not{separator}safe"), "not safe")

    def test_apostrophe_variants_become_one_word(self):
        for apostrophe in "\u2018\u2019\u02bc\u00b4`\uff07":
            self.assertEqual(clean_text(f"I don{apostrophe}t"), "I don't")


class LoadDatasetTests(unittest.TestCase):
    def load(self, body, header="text,label,language"):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "data.csv"
            path.write_text(f"{header}\n{body}", encoding="utf-8")
            return load_dataset(path, LABELS, LANGUAGES)

    def test_incomplete_and_repeated_rows_are_counted(self):
        rows, removed = self.load(
            "Help me,yes,English\nhelp  ME,yes,English\n,yes,English\nHello,,English\n"
        )
        self.assertEqual([row["text"] for row in rows], ["Help me"])
        self.assertEqual(removed, {"missing_value": 2, "duplicate": 1})

    def test_invalid_data_is_refused(self):
        cases = {
            "Missing columns: language": ("Hi,yes\n", "text,label"),
            "unknown label": ("Hi,maybe,English\n",),
            "unknown language": ("Hi,yes,French\n",),
            "two labels": ("Hi,yes,English\nHi,no,English\n",),
            "too many columns": ("Hi,yes,English,extra\n",),
            "Row 4: unknown label": ("Hi,yes,English\n\nBye,maybe,English\n",),
        }
        for message, arguments in cases.items():
            with self.subTest(message), self.assertRaisesRegex(DatasetError, message):
                self.load(*arguments)


class SplitTests(unittest.TestCase):
    ratios = {"train": 0.7, "validation": 0.15, "test": 0.15}

    def test_related_rows_share_a_group(self):
        rows = [
            make_row("Help me", "1"), make_row("Help me!!!", "2"),
            make_row("मेरी मदद करो", "1", language="Hindi"),
            make_row("The sky is blue today", "3"),
        ]
        groups, _ = find_groups(rows, 0.85)
        self.assertEqual(len(set(groups[:3])), 1)
        self.assertNotEqual(groups[3], groups[0])

    def test_split_without_a_language_is_refused(self):
        rows = [make_row(f"{i * 7919} word{i}", str(i), LABELS[i % 2]) for i in range(60)]
        rows.append(make_row("नमस्ते", "hindi", language="Hindi"))
        with self.assertRaisesRegex(DatasetError, "language Hindi"):
            split_rows(rows, self.ratios, 42, 0.85)

    def test_edited_split_is_refused(self):
        with TemporaryDirectory() as name:
            directory = Path(name)
            save_splits({"train": [make_row("Help me", "1")]}, {}, directory)
            self.assertEqual(len(load_split("train", directory)), 1)
            path = directory / "train.csv"
            path.write_text(
                path.read_text(encoding="utf-8").replace("1,", "2,"), encoding="utf-8"
            )
            with self.assertRaisesRegex(DatasetError, "was changed"):
                load_split("train", directory)


class SavedDataTests(unittest.TestCase):
    """The files in the repository agree with the dataset and the settings."""

    @classmethod
    def setUpClass(cls):
        cls.config = load_config("data")
        cls.rows, cls.removed = load_dataset(
            PROJECT_ROOT / cls.config["dataset_path"],
            cls.config["labels"],
            cls.config["languages"],
        )
        cls.splits = {
            name: load_split(name) for name in ("train", "validation", "test")
        }

    def test_splits_are_reproducible_and_complete(self):
        again, _ = split_rows(
            self.rows, self.config["split"], self.config["seed"],
            self.config["near_duplicate_threshold"],
        )
        self.assertEqual(again, self.splits)
        self.assertEqual(sum(map(len, self.splits.values())), len(self.rows))

    def test_no_scenario_is_in_two_splits(self):
        owners = Counter(
            scenario for rows in self.splits.values()
            for scenario in {row["scenario_id"] for row in rows}
        )
        self.assertEqual(max(owners.values()), 1)

    def test_labels_and_languages_are_even_in_every_split(self):
        for name, rows in self.splits.items():
            counts = Counter((row["label"], row["language"]) for row in rows)
            self.assertEqual(len(counts), 6, name)
            self.assertEqual(len(set(counts.values())), 1, name)

    def test_manifest_and_report_describe_the_data(self):
        manifest = load_manifest()
        report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
        self.assertIs(manifest["synthetic"], True)
        self.assertIs(report["synthetic"], True)
        self.assertEqual(manifest["dataset_fingerprint"], fingerprint(self.rows))
        self.assertEqual(
            manifest["rows"], {name: len(rows) for name, rows in self.splits.items()}
        )
        self.assertEqual(report["removed_rows"], self.removed)
        self.assertEqual(report["all"], describe(self.rows))
        self.assertEqual(
            report["splits"],
            {name: describe(rows) for name, rows in self.splits.items()},
        )

    def test_baseline_word_pattern_keeps_negations(self):
        pattern = load_config("baseline")["word_tfidf"]["token_pattern"]
        self.assertEqual(
            re.findall(pattern, "मैं सुरक्षित नहीं हूँ, न घर। I don't"),
            ["मैं", "सुरक्षित", "नहीं", "हूँ", "न", "घर", "I", "don't"],
        )


if __name__ == "__main__":
    unittest.main()
