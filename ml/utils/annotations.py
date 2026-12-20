"""Read and check external sentences and their annotations.

Nothing is corrected, removed or labelled here. Every problem is returned as an
issue, so that a person decides what to do. Messages never repeat a sentence,
because it might contain personal information.
"""

import csv
import re
from pathlib import Path

from ai_engine.nlp.language_detection import detect_language
from ai_engine.nlp.text_preprocessing import NEGATIONS, tokenize_text
from ml.utils.dataset_loader import PROJECT_ROOT, DatasetError, Row
from ml.utils.preprocessing import clean_text


EXTERNAL_DIR = PROJECT_ROOT / "ml" / "external_validation"
ADJUDICATION_FILE = "adjudicated.csv"
COLUMNS = (
    "sample_id", "text", "language", "label", "scenario_category",
    "negation_present", "annotator_id", "annotation_notes", "review_status",
)
ERROR, WARNING = "error", "warning"
# Statuses that come with a label. The others must not have one.
LABELLED = {"annotated", "agreed", "adjudicated"}
SAMPLE_ID = re.compile(r"EXT-\d{4,}")
ANNOTATOR_ID = re.compile(r"A\d{2,}")

# \d also matches Devanagari digits.
SENSITIVE = {
    "email, payment ID or social media name": re.compile(r"@\w+"),
    "web address": re.compile(
        r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|org|net|co\.in|gov\.in)\b", re.I
    ),
    "phone, account or identity number": re.compile(r"\d(?:[\s().-]*\d){7,}"),
    "full date": re.compile(r"(?<!\d)\d{1,2}([/.-])\d{1,2}\1\d{2,4}(?!\d)"),
    "identity or vehicle number": re.compile(
        r"\b(?:(?i:[a-z]{5}\d{4}[a-z])|[A-Z]\d{7}"
        r"|[A-Z]{2}[ -]?\d{1,2}[ -]?[A-Z]{1,3}[ -]?\d{4})\b"
    ),
}
# Often harmless, so a person has to look.
POSSIBLY_SENSITIVE = {
    "a person's name": re.compile(
        r"\b(?:my name is|(?:mera|meri|uska|uski) naam)\b|(?:मेरा|मेरी|उसका|उसकी) नाम", re.I
    ),
    "an address or PIN code": re.compile(
        r"(?<!\d)\d{6}(?!\d)|\b(?:house|flat|plot|makaan) (?:no|number)\b"
        r"|मकान (?:नंबर|नं)", re.I
    ),
}


def read_rows(path: Path) -> tuple[list[Row], list[dict]]:
    """Return every row, with its file and line, and problems with the columns."""
    try:
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            names = reader.fieldnames or []
            raw_rows = [(reader.line_num, raw) for raw in reader]
    except UnicodeDecodeError:
        raise DatasetError(
            f"{path.name} is not UTF-8. In Excel, save it as 'CSV UTF-8'"
        ) from None
    issues = []
    place = {"file": path.name, "line": 1, "sample_id": ""}
    for name in COLUMNS:
        if name not in names:
            issues.append(make_issue(place, "missing_column", f"No column {name}"))
    if set(names) - set(COLUMNS) or len(names) != len(set(names)):
        issues.append(make_issue(
            place, "unexpected_column", "There are repeated or unknown columns"
        ))
    rows = []
    for line, raw in raw_rows:
        row = {name: (raw.get(name) or "").strip() for name in COLUMNS}
        row |= {"file": path.name, "line": line}
        if None in raw:
            issues.append(make_issue(
                row, "too_many_values", "Put quotes around text with commas"
            ))
        rows.append(row)
    return rows, issues


def write_rows(path: Path, rows: list[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # The byte order mark makes Excel show Hindi correctly.
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(
            file, COLUMNS, extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def make_issue(row: Row, check: str, message: str, severity: str = ERROR) -> dict:
    # A value in the wrong column could be private, so only real IDs are shown.
    known = SAMPLE_ID.fullmatch(row["sample_id"])
    return {
        "file": row["file"], "line": row["line"],
        "sample_id": row["sample_id"] if known else "",
        "severity": severity, "check": check, "message": message,
    }


def find_sensitive(text: str, patterns: dict = SENSITIVE) -> list[str]:
    """Return the kinds of personal information found, never the values."""
    cleaned = clean_text(text)
    return [kind for kind, pattern in patterns.items() if pattern.search(cleaned)]


def has_negation(text: str) -> bool:
    return bool(NEGATIONS & set(tokenize_text(clean_text(text))))


def text_key(text: str) -> tuple[str, ...]:
    """Equal for texts that differ only in case, punctuation or spacing."""
    return tuple(tokenize_text(clean_text(text)))


def check_rows(rows: list[Row], config: dict, stage: str) -> list[dict]:
    """Check rows that belong together: all of raw/, or one annotation file.

    `stage` names the entry in `review_statuses` that applies.
    """
    issues = []
    first_id: dict[str, Row] = {}
    first_text: dict[tuple, Row] = {}
    allowed = config["review_statuses"][stage]

    def report(row, check, message, severity=ERROR):
        issues.append(make_issue(row, check, message, severity))

    for row in rows:
        status, label = row["review_status"], row["label"]
        required = ["sample_id", "language", "scenario_category", "review_status"]
        if stage != "raw" and status != "disputed":
            required.append("annotator_id")
        if status in LABELLED:
            required += ["label", "negation_present"]
        if status == "rejected":
            required.append("annotation_notes")
        for name in required:
            if not row[name]:
                report(row, "missing_value", f"{name} is empty")

        for name, values, check in (
            ("language", config["languages"], "unsupported_language"),
            ("label", config["labels"], "invalid_label"),
            ("negation_present", config["negation_values"], "invalid_negation"),
            ("scenario_category", config["scenario_categories"], "invalid_category"),
            ("review_status", allowed, "invalid_review_status"),
        ):
            if row[name] and row[name] not in values:
                report(row, check, f"{name} must be one of: {', '.join(values)}")
        if label and status in {"pending", "disputed", "rejected"}:
            report(row, "unexpected_label", f"A {status} row must not have a label")
        if stage == "raw" and row["annotator_id"]:
            report(row, "unexpected_annotator", "raw/ must not name an annotator")

        for name, pattern, example in (
            ("sample_id", SAMPLE_ID, "EXT-0001"), ("annotator_id", ANNOTATOR_ID, "A01")
        ):
            if row[name] and not pattern.fullmatch(row[name]):
                report(row, f"invalid_{name}", f"{name} must look like {example}")
        if row["sample_id"]:
            first = first_id.setdefault(row["sample_id"], row)
            if first is not row:
                report(row, "duplicate_sample_id",
                       f"Same ID as {first['file']} line {first['line']}")

        key = text_key(row["text"])
        if not key:
            report(row, "empty_text", "The sentence has no words")
        else:
            first = first_text.setdefault(key, row)
            if first is not row:
                report(row, "duplicate_text",
                       f"Same words as {first['file']} line {first['line']}")
            if row["language"] in config["languages"] and (
                detect_language(row["text"])["language"] != row["language"]
            ):
                report(row, "check_language",
                       "The language rules suggest another language", WARNING)
            if row["negation_present"] in config["negation_values"] and (
                (row["negation_present"] == "yes") != has_negation(row["text"])
            ):
                report(row, "check_negation",
                       "The negation word list suggests the opposite", WARNING)

        for name in COLUMNS:
            for kind in find_sensitive(row[name]):
                report(row, "sensitive_information", f"{name} may contain: {kind}")
        for name in ("text", "annotation_notes"):
            for kind in find_sensitive(row[name], POSSIBLY_SENSITIVE):
                report(row, "check_personal_details",
                       f"{name} may contain {kind}", WARNING)
        if label == "ambiguous" and not row["annotation_notes"]:
            report(row, "check_notes", "Say why the sentence is ambiguous", WARNING)
    return issues


def check_against_raw(rows: list[Row], raw: list[Row]) -> list[dict]:
    """Labels are only comparable if everyone read exactly the same sentence."""
    known = {row["sample_id"]: row for row in raw}
    issues = []
    for row in rows:
        source = known.get(row["sample_id"])
        if source is None:
            issues.append(make_issue(row, "unknown_sample", "This ID is not in raw/"))
            continue
        for name in ("text", "language", "scenario_category"):
            if row[name] != source[name]:
                issues.append(make_issue(
                    row, "changed_sentence", f"{name} is not the same as in raw/"
                ))
    return issues


def load_collection(config: dict, directory: Path = EXTERNAL_DIR) -> dict:
    """Read and check raw/ and annotations/. All rows are kept, valid or not."""
    raw, issues, annotators = [], [], {}
    for path in sorted((directory / "raw").glob("*.csv")):
        rows, problems = read_rows(path)
        raw += rows
        issues += problems
    if not raw:
        raise DatasetError("No sentences in raw/. See docs/external-validation.md")
    issues += check_rows(raw, config, "raw")

    adjudicated: list[Row] = []
    for path in sorted((directory / "annotations").glob("*.csv")):
        rows, problems = read_rows(path)
        is_adjudication = path.name == ADJUDICATION_FILE
        stage = "adjudication" if is_adjudication else "annotations"
        issues += problems + check_rows(rows, config, stage)
        issues += check_against_raw(rows, raw)
        if is_adjudication:
            adjudicated = rows
            continue
        names = {row["annotator_id"] for row in rows}
        place = {"file": path.name, "line": 1, "sample_id": ""}
        if len(names) != 1:
            issues.append(make_issue(
                place, "mixed_annotators", "Each file must belong to one annotator"
            ))
        elif names & set(annotators):
            issues.append(make_issue(
                place, "repeated_annotator", "Another file has the same annotator"
            ))
        else:
            annotators[names.pop()] = rows
    return {
        "raw": raw, "annotators": annotators, "adjudicated": adjudicated,
        "issues": issues,
    }
