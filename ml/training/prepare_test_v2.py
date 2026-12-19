"""Validate and freeze the independent synthetic test set for version 2 models.

    python -m ml.training.prepare_test_v2

The set is for final evaluation only. Never train on it or use it to choose a
model. This script stops if a test sentence repeats, or is too similar to, any
version 1 or version 2 sentence.
"""

from ml.training.prepare_data_v2 import SPLITS_DIR as SPLITS_V2_DIR
from ml.training.prepare_data_v2 import count_cues
from ml.utils.dataset_loader import (
    PROJECT_ROOT,
    DatasetError,
    Row,
    describe,
    fingerprint,
    load_config,
    load_dataset,
)
from ml.utils.splitting import SPLIT_NAMES, find_groups, load_split, save_splits


TEST_DIR = PROJECT_ROOT / "ml" / "data" / "test_v2"
TEST_PREFIX = "T2-"


def check_isolated(
    test: list[Row], others: list[Row], threshold: float, prefix: str = TEST_PREFIX
) -> None:
    """Raise an error if the test set shares anything with other data."""
    if any(not row["scenario_id"].startswith(prefix) for row in test):
        raise DatasetError(f"Test scenario IDs must start with {prefix}")
    groups, _ = find_groups(others + test, threshold)
    known = set(groups[:len(others)])
    for row, group in zip(test, groups[len(others):]):
        if group in known:
            raise DatasetError(f"{row['text']!r} is too similar to existing data")


def build(
    settings: dict | None = None, prefix: str = TEST_PREFIX, more: list[Row] = ()
) -> tuple[list[Row], dict]:
    """Return the test rows and the manifest details.

    `settings` gives the path and version of another test set, and `more` the
    rows of earlier test sets that it must not repeat.
    """
    config = load_config("data_v2")
    settings = settings or config["independent_test"]
    rows, removed = load_dataset(
        PROJECT_ROOT / settings["dataset_path"], config["labels"], config["languages"]
    )
    if any(removed.values()):
        raise DatasetError(f"The test set has unusable rows: {removed}")
    others = [row for name in SPLIT_NAMES for row in load_split(name)]
    others += [
        row for name in ("train", "validation")
        for row in load_split(name, SPLITS_V2_DIR)
        if row["scenario_id"].startswith("V2-")
    ]
    others += more
    check_isolated(rows, others, config["near_duplicate_threshold"], prefix)
    return rows, {
        "dataset_version": settings["dataset_version"],
        "synthetic": config["synthetic"],
        "note": config["note"],
        "purpose": "Final evaluation only. Not for training or model selection.",
        "dataset_fingerprint": fingerprint(rows),
        "labels": config["labels"],
        "compared_with_rows": len(others),
        "near_duplicate_threshold": config["near_duplicate_threshold"],
        "statistics": describe(rows),
        "cues": count_cues(rows),
    }


def main() -> None:
    rows, details = build()
    save_splits({"test": rows}, details, TEST_DIR)
    print(f"{details['dataset_version']}: {len(rows)} rows  {describe(rows)['labels']}")
    print(details["note"])
    print(f"Saved: {TEST_DIR.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
