"""Validate the dataset, create the splits and write a statistics report.

    python -m ml.training.prepare_data
"""

import json

from ml.utils.dataset_loader import (
    PROJECT_ROOT,
    describe,
    fingerprint,
    load_config,
    load_dataset,
)
from ml.utils.splitting import save_splits, split_rows


REPORT_PATH = PROJECT_ROOT / "ml" / "reports" / "dataset_statistics.json"


def main() -> None:
    config = load_config("data")
    rows, removed = load_dataset(
        PROJECT_ROOT / config["dataset_path"], config["labels"], config["languages"]
    )
    splits, similar_pairs = split_rows(
        rows, config["split"], config["seed"], config["near_duplicate_threshold"]
    )
    save_splits(
        splits,
        {
            "dataset_version": config["dataset_version"],
            "synthetic": config["synthetic"],
            "note": config["note"],
            "dataset_fingerprint": fingerprint(rows),
            "labels": config["labels"],
            "seed": config["seed"],
            "split": config["split"],
            "near_duplicate_threshold": config["near_duplicate_threshold"],
        },
    )
    report = {
        "dataset_version": config["dataset_version"],
        "synthetic": config["synthetic"],
        "note": config["note"],
        "removed_rows": removed,
        "near_duplicate_pairs_across_scenarios": similar_pairs,
        "all": describe(rows),
        "splits": {name: describe(items) for name, items in splits.items()},
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    print(f"{config['dataset_version']}: {len(rows)} rows, removed {removed}")
    print(config["note"])
    for name, items in splits.items():
        print(f"  {name:<11}{len(items):>4} rows  {describe(items)['labels']}")
    print(f"Report: {REPORT_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
