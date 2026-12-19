"""Load, validate and describe a labelled text dataset.

The CSV needs the columns text, label and language. An optional scenario_id
marks rows that describe the same situation, such as translations.
"""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import mean

import yaml

from ai_engine.nlp.language_detection import detect_language
from ai_engine.nlp.text_preprocessing import normalize_text
from ml.utils.preprocessing import clean_text


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "ml" / "configs"
REQUIRED_COLUMNS = ("text", "label", "language")

Row = dict[str, str]


class DatasetError(ValueError):
    """The dataset cannot be used; the message says what to fix."""


def load_config(name_or_path: str | Path) -> dict:
    """Read a YAML file given by path, or by name from ml/configs."""
    path = Path(name_or_path)
    if not path.suffix:
        path = CONFIG_DIR / f"{path.name}.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_dataset(
    path: str | Path, labels: list[str], languages: list[str]
) -> tuple[list[Row], dict[str, int]]:
    """Return clean rows and a count of those removed.

    Incomplete rows and repeated texts are removed. Unknown labels, unknown
    languages and one text with two labels are errors, because guessing would
    silently change what the model learns.
    """
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = set(REQUIRED_COLUMNS) - set(reader.fieldnames or ())
        if missing:
            raise DatasetError(f"Missing columns: {', '.join(sorted(missing))}")
        # line_num stays right after blank lines and multi-line texts.
        raw_rows = [(reader.line_num, raw) for raw in reader]

    rows: list[Row] = []
    removed = {"missing_value": 0, "duplicate": 0}
    seen: dict[str, str] = {}
    for line, raw in raw_rows:
        if None in raw:
            raise DatasetError(
                f"Row {line}: too many columns. Put quotes around text with commas"
            )
        row = {name: (raw[name] or "").strip() for name in REQUIRED_COLUMNS}
        row["text"] = clean_text(row["text"])
        row["scenario_id"] = (raw.get("scenario_id") or "").strip() or f"line-{line}"
        if not all(row.values()):
            removed["missing_value"] += 1
            continue
        if row["label"] not in labels:
            raise DatasetError(f"Row {line}: unknown label {row['label']!r}")
        if row["language"] not in languages:
            raise DatasetError(f"Row {line}: unknown language {row['language']!r}")

        key = normalize_text(row["text"])
        if key in seen:
            if seen[key] != row["label"]:
                raise DatasetError(f"Row {line}: the same text has two labels")
            removed["duplicate"] += 1
            continue
        seen[key] = row["label"]
        rows.append(row)

    if not rows:
        raise DatasetError("The dataset has no usable rows")
    return rows, removed


def fingerprint(rows: list[Row]) -> str:
    """Identify content regardless of line endings or file formatting.

    scenario_id counts as content, because it decides which rows stay together.
    """
    content = json.dumps(
        [
            [row["scenario_id"], row["text"], row["label"], row["language"]]
            for row in rows
        ],
        ensure_ascii=False,
    )
    return hashlib.sha256(content.encode()).hexdigest()[:16]


def describe(rows: list[Row]) -> dict:
    """Counts and lengths, plus how often the language rules disagree."""
    lengths = [len(row["text"].split()) for row in rows]
    return {
        "rows": len(rows),
        "scenarios": len({row["scenario_id"] for row in rows}),
        "labels": dict(Counter(row["label"] for row in rows)),
        "languages": dict(Counter(row["language"] for row in rows)),
        "words_per_text": {
            "min": min(lengths), "mean": round(mean(lengths), 1), "max": max(lengths)
        },
        "mean_words_by_label": {
            label: round(
                mean(len(r["text"].split()) for r in rows if r["label"] == label), 1
            )
            for label in sorted({row["label"] for row in rows})
        },
        "language_rule_disagreements": sum(
            detect_language(row["text"])["language"] != row["language"]
            for row in rows
        ),
    }
