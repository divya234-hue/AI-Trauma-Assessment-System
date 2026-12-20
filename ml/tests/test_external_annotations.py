"""Schema, validation, agreement, reports and freezing of external annotations.

    python -m unittest discover -s ml/tests

All sentences are fictional and were written for these tests.
"""

import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from sklearn.metrics import cohen_kappa_score

from ml.evaluation.annotator_agreement import (
    agreement,
    cohen_kappa,
    disagreements,
    fleiss_kappa,
)
from ml.evaluation.report_external import write_reports
from ml.training.prepare_external import combine, make_sheets, settle
from ml.utils.annotations import (
    COLUMNS,
    EXTERNAL_DIR,
    LABELLED,
    check_rows,
    find_sensitive,
    load_collection,
    read_rows,
    write_rows,
)
from ml.utils.dataset_loader import DatasetError, load_config
from ml.utils.splitting import load_split


CONFIG = load_config("external_validation")
SENTENCES = [
    ("The landlord hides my letters and laughs about it.", "English", "distress", "no"),
    ("The kettle is not boiling yet.", "English", "no_distress", "yes"),
    ("वह मुझे कमरे में बंद कर देता है।", "Hindi", "distress", "no"),
    ("आज बाज़ार में आम बहुत सस्ते थे।", "Hindi", "no_distress", "no"),
    ("Woh mujhe roz dhamki deta hai.", "Hinglish", "distress", "no"),
    ("Mujhe yeh gaana bahut pasand hai.", "Hinglish", "no_distress", "no"),
]


def make_row(number=1, text="The kettle is on the stove.", **changes):
    return {
        "sample_id": f"EXT-{number:04}", "text": text, "language": "English",
        "label": "", "scenario_category": "other", "negation_present": "",
        "annotator_id": "", "annotation_notes": "", "review_status": "pending",
        "file": "test.csv", "line": number + 1, **changes,
    }


def labelled(number=1, **changes):
    return make_row(number, **{
        "label": "no_distress", "negation_present": "no", "annotator_id": "A01",
        "review_status": "annotated", **changes,
    })


def found(rows, stage="annotations", severity="error"):
    return [
        issue["check"] for issue in check_rows(rows, CONFIG, stage)
        if issue["severity"] == severity
    ]


class SchemaTests(unittest.TestCase):
    def test_columns_and_labels(self):
        self.assertEqual(COLUMNS, (
            "sample_id", "text", "language", "label", "scenario_category",
            "negation_present", "annotator_id", "annotation_notes", "review_status",
        ))
        self.assertEqual(CONFIG["labels"], ["distress", "no_distress", "ambiguous"])
        self.assertEqual(CONFIG["languages"], ["English", "Hindi", "Hinglish"])
        # YAML reads a bare yes or no as true or false.
        self.assertEqual(CONFIG["negation_values"], ["yes", "no"])

    def test_model_labels_exist_and_leave_out_ambiguous(self):
        self.assertEqual(
            set(CONFIG["model_labels"].values()), set(load_config("data_v2")["labels"])
        )
        self.assertNotIn("ambiguous", CONFIG["model_labels"])

    def test_raw_sentences_cannot_have_a_labelled_status(self):
        self.assertFalse(LABELLED & set(CONFIG["review_statuses"]["raw"]))

    def test_template_has_the_schema_and_no_sentences(self):
        rows, issues = read_rows(EXTERNAL_DIR / "guidelines" / "annotation_template.csv")
        self.assertEqual((rows, issues), ([], []))


class ValidationTests(unittest.TestCase):
    def test_valid_rows(self):
        self.assertEqual(check_rows([make_row()], CONFIG, "raw"), [])
        self.assertEqual(check_rows([labelled()], CONFIG, "annotations"), [])

    def test_missing_values(self):
        for name in ("sample_id", "language", "label", "scenario_category",
                     "negation_present", "annotator_id", "review_status"):
            with self.subTest(name):
                # Without a status, the label has nothing to contradict.
                self.assertEqual(found([labelled(**{name: ""})]), ["missing_value"])
        self.assertEqual(
            found([make_row(review_status="rejected")], "raw"), ["missing_value"]
        )

    def test_invalid_values(self):
        for name, value, check in (
            ("label", "Distress", "invalid_label"),
            ("label", "distress_indicator", "invalid_label"),
            ("language", "Marathi", "unsupported_language"),
            ("review_status", "done", "invalid_review_status"),
            ("review_status", "agreed", "invalid_review_status"),
            ("negation_present", "TRUE", "invalid_negation"),
            ("scenario_category", "weather", "invalid_category"),
            ("sample_id", "1", "invalid_sample_id"),
            ("annotator_id", "Priya", "invalid_annotator_id"),
        ):
            with self.subTest(value):
                self.assertEqual(found([labelled(**{name: value})]), [check])

    def test_empty_sentences(self):
        for text in ("", "\u200b", "...", "?!"):
            with self.subTest(ascii(text)):
                self.assertEqual(found([make_row(text=text)], "raw"), ["empty_text"])

    def test_raw_labels_are_refused(self):
        self.assertIn("unexpected_label", found([make_row(label="distress")], "raw"))
        self.assertIn("unexpected_label", found([labelled(review_status="pending")]))

    def test_duplicate_ids(self):
        rows = [make_row(1), make_row(1, "Rice is cooking.", line=9)]
        self.assertEqual(found(rows, "raw"), ["duplicate_sample_id"])

    def test_duplicate_text_ignores_case_punctuation_and_spacing(self):
        for copy in ("the KETTLE is on the stove", "The kettle  is on\u200bthe stove!!"):
            with self.subTest(ascii(copy)):
                self.assertEqual(
                    found([make_row(1), make_row(2, copy)], "raw"), ["duplicate_text"]
                )
        # One negation makes another sentence.
        self.assertEqual(
            found([make_row(1), make_row(2, "The kettle is not on the stove.")], "raw"), []
        )

    def test_sensitive_information(self):
        for text in (
            "Write to someone@example.com", "Pay me at someone@examplebank",
            "Call 00000 00000", "Call +00-00000-00000", "फ़ोन ०००००००००० पर करो",
            "Card 0000 0000 0000", "It is on www.example.com",
            "Born on 01/01/1900", "My card says AAAAA0000A", "Car XX 00 XX 0000",
        ):
            with self.subTest(ascii(text)):
                self.assertIn("sensitive_information", found([make_row(text=text)], "raw"))
        for text in ("I paid 1500 rupees at 10:30.", "Bus 24 leaves in 5 minutes.",
                     "In 2019 we had 12 goats."):
            self.assertEqual(find_sensitive(text), [], text)

    def test_possible_details_are_warnings(self):
        for text in ("My name is Example", "मेरा नाम उदाहरण है", "House number five"):
            with self.subTest(ascii(text)):
                self.assertIn(
                    "check_personal_details",
                    found([make_row(text=text)], "raw", "warning"),
                )

    def test_messages_never_repeat_private_values(self):
        rows = [labelled(
            text="Call 00000 00000", label="00000 00000", sample_id="00000 00000",
            annotation_notes="someone@example.com",
        )]
        issues = check_rows(rows, CONFIG, "annotations")
        self.assertNotIn("00000", json.dumps(issues))
        self.assertNotIn("someone", json.dumps(issues))

    def test_doubtful_negation_is_a_warning(self):
        self.assertEqual(
            found([labelled(negation_present="yes")], severity="warning"),
            ["check_negation"],
        )


class AgreementTests(unittest.TestCase):
    def test_cohen(self):
        # 20 yes-yes, 5 yes-no, 10 no-yes, 15 no-no: observed 0.7, expected 0.5.
        first = ["y"] * 25 + ["n"] * 25
        second = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
        self.assertAlmostEqual(cohen_kappa(first, second), 0.4)
        self.assertAlmostEqual(
            cohen_kappa(first, second), cohen_kappa_score(first, second)
        )
        self.assertEqual(cohen_kappa(["y", "n"], ["y", "n"]), 1)
        self.assertEqual(cohen_kappa(["y", "n"], ["n", "y"]), -1)

    def test_fleiss(self):
        # A textbook example: 10 subjects, 14 raters, 5 categories, kappa 0.210.
        table = [
            (0, 0, 0, 0, 14), (0, 2, 6, 4, 2), (0, 0, 3, 5, 6), (0, 3, 9, 2, 0),
            (2, 2, 8, 1, 1), (7, 7, 0, 0, 0), (3, 2, 6, 3, 0), (2, 5, 3, 2, 2),
            (6, 5, 2, 1, 0), (0, 2, 2, 3, 7),
        ]
        items = [
            [str(label) for label, n in enumerate(row) for _ in range(n)] for row in table
        ]
        self.assertAlmostEqual(fleiss_kappa(items), 0.210, places=3)
        self.assertEqual(fleiss_kappa([["a"] * 3, ["b"] * 3]), 1)

    def test_kappa_without_meaning(self):
        self.assertIsNone(cohen_kappa([], []))
        self.assertIsNone(cohen_kappa(["y", "y"], ["y", "y"]))
        self.assertIsNone(fleiss_kappa([]))
        self.assertIsNone(fleiss_kappa([["a", "a", "a"]]))
        with self.assertRaises(ValueError):
            cohen_kappa(["y"], [])
        with self.assertRaises(ValueError):
            fleiss_kappa([["a", "b"], ["a"]])

    def test_groups_use_only_sentences_everyone_labelled(self):
        def sheet(labels):
            return [
                labelled(i, label=label, language=language)
                for i, (label, language) in enumerate(
                    zip(labels, ["English", "English", "Hindi", "Hindi"])
                )
            ]

        one = sheet(["distress", "no_distress", "distress", "no_distress"])
        two = sheet(["distress", "no_distress", "no_distress", ""])
        result = agreement({"A01": one, "A02": two}, CONFIG["languages"])
        self.assertEqual(result["groups"]["All"]["method"], "Cohen")
        self.assertEqual(result["groups"]["All"]["sentences"], 3)
        self.assertEqual(result["groups"]["English"]["kappa"], 1)
        self.assertEqual(result["groups"]["Hindi"]["all_agree"], 0)
        self.assertIsNone(result["groups"]["Hinglish"]["kappa"])
        result = agreement({"A01": one, "A02": two, "A03": one}, CONFIG["languages"])
        self.assertEqual(result["groups"]["All"]["method"], "Fleiss")
        self.assertEqual(result["pairs"]["A01 and A03"]["kappa"], 1)
        self.assertEqual(agreement({"A01": one}, CONFIG["languages"])["groups"], {})

    def test_disagreements(self):
        rejected = labelled(3, label="", negation_present="", review_status="rejected")
        result = disagreements({
            "A01": [labelled(1), labelled(2), labelled(3), labelled(4)],
            "A02": [labelled(1), labelled(2, label="ambiguous"), rejected,
                    labelled(4, negation_present="yes")],
        })
        self.assertEqual(
            [(r["sample_id"], r["differs_in"]) for r in result],
            [("EXT-0002", "label"), ("EXT-0003", "label"),
             ("EXT-0004", "negation_present")],
        )
        self.assertIn("A02: rejected", result[1]["decisions"])


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.raw = [
            make_row(i, text, language=language)
            for i, (text, language, _, _) in enumerate(SENTENCES, 1)
        ]
        write_rows(self.directory / "raw" / "batch.csv", self.raw)

    def annotate(self, name, changes=None):
        path = self.directory / "annotations" / f"{name}.csv"
        rows, _ = read_rows(path)
        for row in rows:
            number = int(row["sample_id"][-4:])
            _, _, label, negation = SENTENCES[number - 1]
            row |= {
                "label": label, "negation_present": negation,
                "review_status": "annotated", **(changes or {}).get(number, {}),
            }
        write_rows(path, rows)

    def prepare(self, changes=None):
        make_sheets(["A01", "A02"], CONFIG, self.directory)
        self.annotate("A01")
        self.annotate("A02", changes)

    def others(self):
        return [{"scenario_id": "D001", "text": "Completely unrelated words here."}]

    def test_sheets_have_no_labels_and_are_never_overwritten(self):
        paths = make_sheets(["A01", "A02"], CONFIG, self.directory)
        one, two = (read_rows(path)[0] for path in paths)
        self.assertEqual({row["label"] for row in one + two}, {""})
        self.assertNotEqual(
            [r["sample_id"] for r in one], [r["sample_id"] for r in two]
        )
        self.assertEqual(
            {r["sample_id"]: r["text"] for r in one},
            {r["sample_id"]: r["text"] for r in self.raw},
        )
        with self.assertRaisesRegex(DatasetError, "already has a sheet"):
            make_sheets(["A03", "A01"], CONFIG, self.directory)
        self.assertFalse((self.directory / "annotations" / "A03.csv").exists())
        with self.assertRaisesRegex(DatasetError, "real names"):
            make_sheets(["Priya"], CONFIG, self.directory)

    def test_invalid_rows_are_kept_and_reported(self):
        path = self.directory / "raw" / "batch.csv"
        write_rows(path, [*self.raw, make_row(1, "", language="French")])
        before = path.read_bytes()
        collection = load_collection(CONFIG, self.directory)
        self.assertEqual(len(collection["raw"]), 7)
        self.assertEqual(
            {issue["check"] for issue in collection["issues"]},
            {"duplicate_sample_id", "empty_text", "unsupported_language"},
        )
        reports = write_reports(collection, CONFIG, self.directory / "reports")
        with reports[1].open(encoding="utf-8-sig", newline="") as file:
            self.assertEqual(len(list(csv.DictReader(file))), 3)
        with self.assertRaisesRegex(DatasetError, "Fix these first"):
            combine(CONFIG, self.directory, self.others())
        self.assertEqual(path.read_bytes(), before)

    def test_broken_files(self):
        path = self.directory / "raw" / "other.csv"
        path.write_text("sample_id,text\nEXT-0009,Tea, please\n", encoding="utf-8")
        checks = [i["check"] for i in load_collection(CONFIG, self.directory)["issues"]]
        self.assertEqual(checks.count("missing_column"), 7)
        self.assertIn("too_many_values", checks)
        path.write_bytes("text\nनहीं".encode("utf-16"))
        with self.assertRaisesRegex(DatasetError, "CSV UTF-8"):
            load_collection(CONFIG, self.directory)

    def test_changed_sentence_and_repeated_annotator(self):
        self.prepare()
        path = self.directory / "annotations" / "A02.csv"
        rows, _ = read_rows(path)
        rows[0]["text"] += " Really."
        rows[1]["sample_id"] = "EXT-0099"
        for row in rows:
            row["annotator_id"] = "A01"
        write_rows(path, rows)
        checks = {i["check"] for i in load_collection(CONFIG, self.directory)["issues"]}
        self.assertLessEqual(
            {"changed_sentence", "unknown_sample", "repeated_annotator"}, checks
        )

    def test_agreed_labels_are_frozen(self):
        ambiguous = {"label": "ambiguous", "annotation_notes": "No context."}
        self.prepare({6: ambiguous})
        self.annotate("A01", {6: ambiguous})
        settled = combine(CONFIG, self.directory, self.others())
        self.assertEqual(len(settled["final"]), 6)
        processed = self.directory / "processed"
        rows = load_split("test", processed)
        self.assertEqual(len(rows), 5)  # The ambiguous sentence is not scored.
        self.assertEqual(
            {row["label"] for row in rows}, {"distress_indicator", "no_distress_indicator"}
        )
        final, issues = read_rows(processed / "final.csv")
        self.assertEqual(issues, [])
        self.assertEqual({row["review_status"] for row in final}, {"agreed"})
        self.assertEqual({row["annotator_id"] for row in final}, {"A01+A02"})

        combine(CONFIG, self.directory, self.others())  # The same labels are fine.
        flipped = {1: {"label": "no_distress"}}
        self.annotate("A01", flipped)
        self.annotate("A02", flipped)
        with self.assertRaisesRegex(DatasetError, "already frozen"):
            combine(CONFIG, self.directory, self.others())
        self.assertEqual(load_split("test", processed), rows)

    def test_disagreements_need_a_person(self):
        self.prepare({1: {"label": "ambiguous", "annotation_notes": "Could be a joke."}})
        settled = combine(CONFIG, self.directory, self.others())
        self.assertEqual(len(settled["disputed"]), 1)
        processed = self.directory / "processed"
        self.assertFalse((processed / "test.csv").exists())
        rows, _ = read_rows(processed / "to_adjudicate.csv")
        self.assertEqual((rows[0]["label"], rows[0]["review_status"]), ("", "disputed"))

        target = self.directory / "annotations" / "adjudicated.csv"
        write_rows(target, rows)  # Saved but not decided yet.
        self.assertEqual(
            len(combine(CONFIG, self.directory, self.others())["disputed"]), 1
        )
        rows[0] |= {"label": "distress", "negation_present": "no",
                    "annotator_id": "A03", "review_status": "adjudicated"}
        write_rows(target, rows)
        settled = combine(CONFIG, self.directory, self.others())
        self.assertEqual(settled["disputed"], [])
        self.assertEqual(
            json.loads((processed / "manifest.json").read_text("utf-8"))["adjudicated"], 1
        )

    def test_adjudicator_cannot_overrule_agreement(self):
        self.prepare()
        write_rows(self.directory / "annotations" / "adjudicated.csv", [
            {**self.raw[0], "label": "ambiguous", "negation_present": "no",
             "annotator_id": "A03", "annotation_notes": "x",
             "review_status": "adjudicated"},
        ])
        with self.assertRaisesRegex(DatasetError, "nobody disagreed"):
            combine(CONFIG, self.directory, self.others())

    def test_unfinished_and_rejected_sentences(self):
        waiting = {"label": "", "negation_present": "", "review_status": "pending"}
        rejected = {"label": "", "negation_present": "", "review_status": "rejected",
                    "annotation_notes": "Not clear."}
        self.prepare({1: waiting, 2: rejected})
        self.annotate("A01", {2: rejected})
        settled = settle(load_collection(CONFIG, self.directory), 2)
        self.assertEqual(
            {name: len(rows) for name, rows in settled.items()},
            {"final": 4, "rejected": 1, "disputed": 0, "waiting": 1},
        )

    def test_copies_of_project_data_are_refused(self):
        self.prepare()
        others = [{"scenario_id": "D001", "text": SENTENCES[0][0].upper()}]
        with self.assertRaisesRegex(DatasetError, "EXT-0001"):
            combine(CONFIG, self.directory, others)
        self.assertFalse((self.directory / "processed" / "test.csv").exists())

    def test_report_has_every_section_and_no_sentences(self):
        self.prepare({1: {"label": "no_distress"}})
        collection = load_collection(CONFIG, self.directory)
        paths = write_reports(collection, CONFIG, self.directory / "reports")
        text = paths[0].read_text("utf-8")
        for heading in ("Dataset size", "Language distribution", "Label distribution",
                        "Annotation agreement", "Missing data", "Duplicate analysis",
                        "Known limitations"):
            self.assertIn(f"## {heading}", text)
        self.assertNotIn("$", text)
        # 5 of 6 agree; chance agreement is (3*2 + 3*4) / 36, so kappa is 2/3.
        self.assertIn("| All | 6 | 5 (83%) | 0.667 | Cohen |", text)
        self.assertIn("EXT-0001", paths[2].read_text("utf-8-sig"))
        for path in paths:
            for sentence, *_ in SENTENCES:
                self.assertNotIn(sentence, path.read_text("utf-8-sig"))


if __name__ == "__main__":
    unittest.main()
