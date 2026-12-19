"""Reproducible train, validation and test splits without leakage."""

import csv
import json
import random
from collections import defaultdict
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer

from ai_engine.nlp.text_preprocessing import normalize_text, tokenize_text
from ml.utils.dataset_loader import PROJECT_ROOT, DatasetError, Row, fingerprint


SPLITS_DIR = PROJECT_ROOT / "ml" / "data" / "splits"
SPLIT_NAMES = ("train", "validation", "test")
COLUMNS = ("scenario_id", "text", "label", "language")


def find_groups(rows: list[Row], threshold: float) -> tuple[list[int], int]:
    """Give related rows one group number.

    Rows are related if they share a scenario_id, such as translations of one
    sentence, if their words are the same and only punctuation differs, or if
    their character patterns are at least `threshold` similar.
    Returns the groups and the number of similar pairs found across scenarios.
    """
    parent = list(range(len(rows)))

    def root(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    # Very short texts need the word check: "Help me" and "Help me!" fall below
    # the similarity threshold.
    first: dict[tuple, int] = {}
    for index, row in enumerate(rows):
        for key in (
            ("scenario", row["scenario_id"]),
            ("words", *tokenize_text(row["text"])),
        ):
            parent[root(index)] = root(first.setdefault(key, index))

    vectors = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(3, 3), preprocessor=normalize_text
    ).fit_transform(row["text"] for row in rows)
    similar = (vectors @ vectors.T).tocoo()
    pairs = 0
    for left, right, score in zip(similar.row, similar.col, similar.data):
        if left < right and score >= threshold:
            pairs += rows[left]["scenario_id"] != rows[right]["scenario_id"]
            parent[root(int(left))] = root(int(right))
    return [root(index) for index in range(len(rows))], pairs


def split_rows(
    rows: list[Row], ratios: dict[str, float], seed: int, threshold: float
) -> tuple[dict[str, list[Row]], int]:
    """Split whole groups, keeping label and language proportions even."""
    if set(ratios) != set(SPLIT_NAMES) or abs(sum(ratios.values()) - 1) > 1e-9:
        raise DatasetError("Split ratios for train, validation and test must sum to 1")

    groups, similar_pairs = find_groups(rows, threshold)
    members: dict[int, list[Row]] = defaultdict(list)
    for row, group in zip(rows, groups):
        members[group].append(row)
    strata: dict[tuple, list[int]] = defaultdict(list)
    for group, items in members.items():
        kind = tuple(sorted({(row["label"], row["language"]) for row in items}))
        strata[kind].append(group)

    chooser = random.Random(seed)
    assigned: dict[int, str] = {}
    for kind in sorted(strata):
        candidates = strata[kind]
        chooser.shuffle(candidates)
        test_end = round(len(candidates) * ratios["test"])
        validation_end = test_end + round(len(candidates) * ratios["validation"])
        for position, group in enumerate(candidates):
            assigned[group] = (
                "test" if position < test_end
                else "validation" if position < validation_end
                else "train"
            )

    splits: dict[str, list[Row]] = {name: [] for name in SPLIT_NAMES}
    for row, group in zip(rows, groups):
        splits[assigned[group]].append(row)
    for name, items in splits.items():
        for column in ("label", "language"):
            lacking = {row[column] for row in rows} - {row[column] for row in items}
            if lacking:
                raise DatasetError(
                    f"The dataset is too small: {name} has no rows with {column} "
                    f"{', '.join(sorted(lacking))}"
                )
    return splits, similar_pairs


def save_splits(
    splits: dict[str, list[Row]], details: dict, directory: Path = SPLITS_DIR
) -> dict:
    """Write one CSV per split and a manifest that identifies their content."""
    directory.mkdir(parents=True, exist_ok=True)
    for name, rows in splits.items():
        with (directory / f"{name}.csv").open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    manifest = {
        **details,
        "rows": {name: len(rows) for name, rows in splits.items()},
        "fingerprints": {name: fingerprint(rows) for name, rows in splits.items()},
    }
    (directory / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return manifest


def load_manifest(directory: Path = SPLITS_DIR) -> dict:
    path = directory / "manifest.json"
    if not path.is_file():
        raise DatasetError("No splits found. Run: python -m ml.training.prepare_data")
    return json.loads(path.read_text(encoding="utf-8"))


def load_split(name: str, directory: Path = SPLITS_DIR) -> list[Row]:
    """Read one split and refuse it if it was edited after it was made."""
    expected = load_manifest(directory)["fingerprints"][name]
    with (directory / f"{name}.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if fingerprint(rows) != expected:
        raise DatasetError(
            f"The {name} split was changed after it was created. "
            "Run: python -m ml.training.prepare_data"
        )
    return rows
