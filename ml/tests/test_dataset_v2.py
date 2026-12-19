"""Dataset version 2, its splits, and the preservation of version 1.

    python -m unittest discover -s ml/tests
"""

import csv
import json
import unittest
from collections import Counter

from ai_engine.nlp.text_preprocessing import NEGATIONS, tokenize_text
from ml.training.prepare_data_v2 import (
    NEW_PREFIX,
    REPORT_PATH,
    SPLITS_DIR,
    build,
    extend_splits,
)
from ml.utils.dataset_loader import (
    PROJECT_ROOT,
    DatasetError,
    fingerprint,
    load_config,
    load_dataset,
)
from ml.utils.splitting import (
    COLUMNS,
    SPLIT_NAMES,
    find_groups,
    load_manifest,
    load_split,
)


DISTRESS, OTHER = "distress_indicator", "no_distress_indicator"
LANGUAGES = ("English", "Hindi", "Hinglish")


def key(row):
    return tuple(row[column] for column in COLUMNS)


class DatasetV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = load_config("data_v2")
        cls.path = PROJECT_ROOT / cls.config["dataset_path"]
        cls.rows, cls.removed = load_dataset(
            cls.path, cls.config["labels"], cls.config["languages"]
        )
        cls.new = [r for r in cls.rows if r["scenario_id"].startswith(NEW_PREFIX)]
        cls.splits = {
            name: load_split(name, SPLITS_DIR) for name in ("train", "validation")
        }
        cls.version_1 = {name: load_split(name) for name in SPLIT_NAMES}

    def test_schema(self):
        with self.path.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            raw = list(reader)
        self.assertEqual(tuple(reader.fieldnames), COLUMNS)
        for row in raw:
            self.assertEqual(set(row), set(COLUMNS))
            self.assertTrue(all(value and value.strip() for value in row.values()), row)
        self.assertEqual(len(raw), len(self.rows))

    def test_labels_are_balanced_within_each_language(self):
        for rows in (self.new, self.rows, *self.splits.values()):
            counts = Counter((row["language"], row["label"]) for row in rows)
            self.assertEqual(
                set(counts), {(name, label) for name in LANGUAGES
                              for label in (DISTRESS, OTHER)}
            )
            self.assertEqual(len(set(counts.values())), 1)
        self.assertEqual(len(self.new), 600)

    def test_negation_is_similar_for_both_labels(self):
        for name, rows in self.splits.items():
            for language in LANGUAGES:
                share = {}
                for label in (DISTRESS, OTHER):
                    chosen = [
                        r for r in rows if (r["language"], r["label"]) == (language, label)
                    ]
                    share[label] = sum(
                        bool(NEGATIONS & set(tokenize_text(r["text"]))) for r in chosen
                    ) / len(chosen)
                with self.subTest(split=name, language=language):
                    self.assertGreater(min(share.values()), 0.15)
                    self.assertLess(abs(share[DISTRESS] - share[OTHER]), 0.1)

    def test_sentence_lengths_vary(self):
        for label in (DISTRESS, OTHER):
            lengths = [len(r["text"].split()) for r in self.new if r["label"] == label]
            self.assertLessEqual(min(lengths), 5)
            self.assertGreaterEqual(max(lengths), 16)

    def test_no_duplicates_or_contradictions(self):
        self.assertEqual(self.removed, {"missing_value": 0, "duplicate": 0})
        # Ignores case and punctuation, and includes the reserved test split.
        texts = Counter(
            tuple(tokenize_text(r["text"])) for r in self.rows + self.version_1["test"]
        )
        self.assertEqual([text for text, count in texts.items() if count > 1], [])

    def test_scenarios_and_near_copies_stay_in_one_split(self):
        parts = {**self.splits, "reserved test": self.version_1["test"]}
        rows = [row for items in parts.values() for row in items]
        names = [name for name, items in parts.items() for _ in items]
        groups, _ = find_groups(rows, self.config["near_duplicate_threshold"])
        owners = {}
        for name, group, row in zip(names, groups, rows):
            self.assertEqual(owners.setdefault(group, name), name, row["text"])
            self.assertEqual(
                owners.setdefault(row["scenario_id"], name), name, row["text"]
            )

    def test_new_scenarios_have_every_language(self):
        scenarios = {}
        for row in self.new:
            scenarios.setdefault(row["scenario_id"], []).append(row)
        for name, rows in scenarios.items():
            # Contrast scenarios (X) hold a distress and an everyday version.
            labels = 2 if name.startswith(f"{NEW_PREFIX}X") else 1
            self.assertEqual(len({r["label"] for r in rows}), labels, name)
            self.assertEqual(
                Counter(r["language"] for r in rows),
                dict.fromkeys(LANGUAGES, labels), name,
            )

    def test_splits_manifest_and_report_are_reproducible(self):
        _, splits, details, report = build()
        self.assertEqual(splits, self.splits)
        manifest = load_manifest(SPLITS_DIR)
        self.assertEqual({name: manifest[name] for name in details}, details)
        self.assertEqual(manifest["rows"], {"train": 870, "validation": 240})
        self.assertIs(manifest["synthetic"], True)
        self.assertEqual(json.loads(REPORT_PATH.read_text(encoding="utf-8")), report)

    def test_version_1_is_unchanged(self):
        # Recorded before version 2 was made.
        manifest = load_manifest()
        self.assertEqual(manifest["dataset_fingerprint"], "f0a4157181ac333b")
        self.assertEqual(manifest["fingerprints"], {
            "train": "1eb2896f906478df",
            "validation": "af4ee44a2f0e09bb",
            "test": "c441aaab4b2dacff",
        })
        config = load_config("data")
        rows, _ = load_dataset(
            PROJECT_ROOT / config["dataset_path"], config["labels"], config["languages"]
        )
        self.assertEqual(fingerprint(rows), manifest["dataset_fingerprint"])

    def test_version_1_rows_keep_their_split_and_test_stays_out(self):
        for name in ("train", "validation"):
            kept = [r for r in self.splits[name]
                    if not r["scenario_id"].startswith(NEW_PREFIX)]
            self.assertEqual(kept, self.version_1[name])
        present = {key(row) for row in self.rows}
        self.assertFalse(present & {key(row) for row in self.version_1["test"]})
        self.assertFalse((SPLITS_DIR / "test.csv").exists())
        self.assertEqual(
            load_manifest(SPLITS_DIR)["reserved_test"]["fingerprint"],
            fingerprint(self.version_1["test"]),
        )

    def test_unsafe_versions_are_refused(self):
        test_row = self.version_1["test"][0]
        near_copy = {**test_row, "scenario_id": "V2-Z001", "text": test_row["text"] + "!"}
        unnamed = {**self.new[0], "scenario_id": "D999", "text": "Something else"}
        cases = {
            "reserved version 1 test rows": self.rows + [test_row],
            "too similar to a reserved": self.rows + [near_copy],
            "lacks some version 1": self.new,
            "must start with": self.rows + [unnamed],
        }
        for message, rows in cases.items():
            with self.subTest(message), self.assertRaisesRegex(DatasetError, message):
                extend_splits(rows, self.version_1, 0.25, 42, 0.85)


if __name__ == "__main__":
    unittest.main()
