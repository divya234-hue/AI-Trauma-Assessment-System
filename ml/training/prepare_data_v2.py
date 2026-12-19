"""Validate dataset version 2, create its splits and write a statistics report.

    python -m ml.training.prepare_data_v2

Version 2 is the version 1 train and validation rows plus new sentences. The
version 1 files are only read. Its test split stays reserved: it is read here to
prove that nothing in version 2 repeats it, and is never copied.
"""

import json
import random
from collections import Counter, defaultdict

from ai_engine.nlp.text_preprocessing import NEGATIONS, tokenize_text
from ml.utils.dataset_loader import (
    PROJECT_ROOT,
    DatasetError,
    Row,
    describe,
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
    save_splits,
)


SPLITS_DIR = PROJECT_ROOT / "ml" / "data" / "splits_v2"
REPORT_PATH = PROJECT_ROOT / "ml" / "reports" / "dataset_statistics_v2.json"
NEW_PREFIX = "V2-"
# Words that the version 1 model used as shortcuts, according to the error analysis.
CUES = {
    "negation": NEGATIONS,
    "first person": frozenset(
        "i me my मैं मैंने मुझे मेरा मेरी मेरे main maine mujhe mera meri mere".split()
    ),
    "the": frozenset({"the"}),
    "is / am": frozenset("is am है हूँ hai hoon".split()),
}


def extend_splits(
    rows: list[Row],
    version_1: dict[str, list[Row]],
    share: float,
    seed: int,
    threshold: float,
) -> tuple[dict[str, list[Row]], int]:
    """Keep version 1 rows in their split and divide the new scenarios.

    Each category of new scenario, the letter in its ID, is divided separately,
    so that validation gets some of every kind. Returns the splits and the
    number of similar pairs found across scenarios.
    """

    def key(row: Row) -> tuple:
        return tuple(row[column] for column in COLUMNS)

    old = {key(row): name for name, items in version_1.items() for row in items}
    present = {key(row) for row in rows}
    if any(old.get(item) == "test" for item in present):
        raise DatasetError("Version 2 contains reserved version 1 test rows")
    if any(name != "test" and item not in present for item, name in old.items()):
        raise DatasetError("Version 2 lacks some version 1 train or validation rows")
    if any(
        key(row) not in old and not row["scenario_id"].startswith(NEW_PREFIX)
        for row in rows
    ):
        raise DatasetError(f"New scenario IDs must start with {NEW_PREFIX}")

    # Test rows take part in the comparison only, to reveal near-copies of them.
    compared = rows + version_1["test"]
    groups, similar_pairs = find_groups(compared, threshold)
    owners: dict[int, str] = {}
    for row, group in zip(compared, groups):
        name = old.get(key(row))
        if name and owners.setdefault(group, name) != name:
            raise DatasetError(f"{row['text']!r} links two version 1 splits")
    for row, group in zip(rows, groups):
        if owners.get(group) == "test":
            raise DatasetError(f"{row['text']!r} is too similar to a reserved test row")

    categories: dict[str, list[int]] = defaultdict(list)
    for row, group in zip(rows, groups):
        category = row["scenario_id"].removeprefix(NEW_PREFIX)[0]
        if group not in owners and group not in categories[category]:
            categories[category].append(group)
    chooser = random.Random(seed)
    for category in sorted(categories):
        candidates = categories[category]
        chooser.shuffle(candidates)
        cut = round(len(candidates) * share)
        for position, group in enumerate(candidates):
            owners.setdefault(group, "validation" if position < cut else "train")

    splits: dict[str, list[Row]] = {"train": [], "validation": []}
    for row, group in zip(rows, groups):
        splits[owners[group]].append(row)
    return splits, similar_pairs


def count_cues(rows: list[Row]) -> dict:
    """For each cue, language and label: sentences containing it, out of all."""
    totals = Counter((row["language"], row["label"]) for row in rows)
    result = {}
    for cue, words in CUES.items():
        found = Counter(
            (row["language"], row["label"]) for row in rows
            if words & set(tokenize_text(row["text"]))
        )
        result[cue] = {
            language: {
                label: {"with": found[language, label], "rows": totals[language, label]}
                for label in sorted({row["label"] for row in rows})
            }
            for language in sorted({row["language"] for row in rows})
            if cue != "the" or language == "English"
        }
    return result


def build() -> tuple[dict, dict[str, list[Row]], dict, dict]:
    """Return the settings, splits, manifest details and report."""
    config = load_config("data_v2")
    rows, removed = load_dataset(
        PROJECT_ROOT / config["dataset_path"], config["labels"], config["languages"]
    )
    version_1 = {name: load_split(name) for name in SPLIT_NAMES}
    manifest_1 = load_manifest()
    splits, similar_pairs = extend_splits(
        rows, version_1, config["new_validation_share"], config["seed"],
        config["near_duplicate_threshold"],
    )
    new = [row for row in rows if row["scenario_id"].startswith(NEW_PREFIX)]
    header = {
        "dataset_version": config["dataset_version"],
        "synthetic": config["synthetic"],
        "note": config["note"],
    }
    details = {
        **header,
        "dataset_fingerprint": fingerprint(rows),
        "labels": config["labels"],
        "seed": config["seed"],
        "new_validation_share": config["new_validation_share"],
        "near_duplicate_threshold": config["near_duplicate_threshold"],
        "based_on": {
            "dataset_version": manifest_1["dataset_version"],
            "dataset_fingerprint": manifest_1["dataset_fingerprint"],
        },
        "reserved_test": {
            "path": "ml/data/splits/test.csv",
            "rows": len(version_1["test"]),
            "fingerprint": manifest_1["fingerprints"]["test"],
            "note": "Version 1 test split. Not part of version 2, and not copied.",
        },
    }
    report = {
        **header,
        "removed_rows": removed,
        "near_duplicate_pairs_across_scenarios": similar_pairs,
        "all": describe(rows),
        "new_rows": describe(new),
        "splits": {name: describe(items) for name, items in splits.items()},
        "cues": {
            "version_1_train_and_validation": count_cues(
                version_1["train"] + version_1["validation"]
            ),
            "new_rows": count_cues(new),
            "version_2": count_cues(rows),
            **{f"version_2_{name}": count_cues(items) for name, items in splits.items()},
        },
    }
    return config, splits, details, report


def main() -> None:
    config, splits, details, report = build()
    save_splits(splits, details, SPLITS_DIR)
    REPORT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(
        f"{config['dataset_version']}: {report['all']['rows']} rows, "
        f"{report['new_rows']['rows']} of them new, removed {report['removed_rows']}"
    )
    print(config["note"])
    for name, items in splits.items():
        print(f"  {name:<11}{len(items):>4} rows  {describe(items)['labels']}")
    print(f"Report: {REPORT_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
