"""Make annotation sheets, then combine finished ones into a frozen test set.

    python -m ml.training.prepare_external sheets A01 A02
    python -m ml.training.prepare_external combine

Labels only ever come from people. Sentences on which they disagree go to
processed/to_adjudicate.csv, and nothing is frozen until all are settled: leaving
out the difficult ones would make every later score look better than it is.
"""

import argparse
import random
from collections import Counter
from pathlib import Path

from ml.evaluation.annotator_agreement import disagreements
from ml.training.prepare_data_v2 import SPLITS_DIR as SPLITS_V2_DIR
from ml.training.prepare_test_v2 import TEST_DIR as TEST_V2_DIR
from ml.training.prepare_test_v3 import TEST_DIR as TEST_V3_DIR
from ml.utils.annotations import (
    ADJUDICATION_FILE,
    ANNOTATOR_ID,
    ERROR,
    EXTERNAL_DIR,
    load_collection,
    write_rows,
)
from ml.utils.dataset_loader import DatasetError, Row, fingerprint, load_config
from ml.utils.splitting import (
    SPLIT_NAMES,
    find_groups,
    load_manifest,
    load_split,
    save_splits,
)


def require_valid(collection: dict) -> None:
    errors = Counter(i["check"] for i in collection["issues"] if i["severity"] == ERROR)
    if errors:
        found = ", ".join(f"{check} ({count})" for check, count in errors.items())
        raise DatasetError(
            f"Fix these first: {found}. "
            "For the lines, run: python -m ml.evaluation.report_external"
        )


def make_sheets(
    names: list[str], config: dict, directory: Path = EXTERNAL_DIR
) -> list[Path]:
    """Write one unlabelled copy of the sentences for each annotator.

    Each has its own order, so that tiredness does not affect the same sentences.
    """
    collection = load_collection(config, directory)
    require_valid(collection)
    paths = []
    for name in names:
        if not ANNOTATOR_ID.fullmatch(name):
            raise DatasetError("Annotator IDs must look like A01. Do not use real names")
        path = directory / "annotations" / f"{name}.csv"
        if path.exists() or name in collection["annotators"]:
            raise DatasetError(f"{name} already has a sheet. It was not changed")
        paths.append(path)
    for name, path in zip(names, paths):
        rows = [
            {**row, "annotator_id": name, "negation_present": "", "annotation_notes": ""}
            for row in collection["raw"] if row["review_status"] == "pending"
        ]
        random.Random(name).shuffle(rows)
        write_rows(path, rows)
    return paths


def settle(collection: dict, minimum: int) -> dict[str, list[Row]]:
    """Sort sentences into final, rejected, disputed and waiting."""
    result = {"final": [], "rejected": [], "disputed": [], "waiting": []}
    by_annotator = {
        name: {row["sample_id"]: row for row in rows}
        for name, rows in collection["annotators"].items()
    }
    differing = {item["sample_id"]: item for item in disagreements(collection["annotators"])}
    decided = {row["sample_id"]: row for row in collection["adjudicated"]}
    for raw in collection["raw"]:
        key = raw["sample_id"]
        rows = {name: r[key] for name, r in by_annotator.items() if key in r}
        statuses = {row["review_status"] for row in rows.values()}
        if raw["review_status"] == "rejected":
            result["rejected"].append(raw)
        elif len(rows) < minimum or "pending" in statuses:
            result["waiting"].append(raw)
        elif key in differing:
            decision = decided.get(key)
            if decision is None or decision["review_status"] == "disputed":
                result["disputed"].append({
                    **raw, "label": "", "negation_present": "", "annotator_id": "",
                    "annotation_notes": differing[key]["decisions"],
                    "review_status": "disputed",
                })
            elif decision["review_status"] == "rejected":
                result["rejected"].append(decision)
            else:
                result["final"].append(decision)
        elif statuses == {"rejected"}:
            result["rejected"].append(next(iter(rows.values())))
        else:
            one = next(iter(rows.values()))
            notes = [f"{n}: {r['annotation_notes']}" for n, r in sorted(rows.items())
                     if r["annotation_notes"]]
            result["final"].append({
                **one, "annotator_id": "+".join(sorted(rows)),
                "annotation_notes": "; ".join(notes), "review_status": "agreed",
            })
    needless = set(decided) - set(differing)
    if needless:
        raise DatasetError(
            f"{ADJUDICATION_FILE} decides sentences on which nobody disagreed: "
            f"{', '.join(sorted(needless))}"
        )
    return result


def project_rows() -> list[Row]:
    """Every sentence already in the project, for finding copies only."""
    sources = [(name, None) for name in SPLIT_NAMES]
    sources += [("train", SPLITS_V2_DIR), ("validation", SPLITS_V2_DIR)]
    sources += [("test", TEST_V2_DIR), ("test", TEST_V3_DIR)]
    return [
        row for name, directory in sources
        for row in (load_split(name, directory) if directory else load_split(name))
    ]


def find_copies(rows: list[Row], others: list[Row], threshold: float) -> list[str]:
    """IDs of sentences that repeat, or are very similar to, project data."""
    groups, _ = find_groups(others + rows, threshold)
    known = set(groups[:len(others)])
    return [
        row["scenario_id"]
        for row, group in zip(rows, groups[len(others):]) if group in known
    ]


def combine(
    config: dict, directory: Path = EXTERNAL_DIR, others: list[Row] | None = None
) -> dict[str, list[Row]]:
    """Write final.csv, test.csv and a manifest, or the list of open disputes."""
    collection = load_collection(config, directory)
    require_valid(collection)
    settled = settle(collection, config["minimum_annotators"])
    processed = directory / "processed"
    # Rewritten every time, so that it never lists a dispute that was settled.
    write_rows(processed / "to_adjudicate.csv", settled["disputed"])
    if settled["disputed"] or settled["waiting"]:
        return settled

    test = [
        {"scenario_id": row["sample_id"], "text": row["text"],
         "label": config["model_labels"][row["label"]], "language": row["language"]}
        for row in settled["final"] if row["label"] in config["model_labels"]
    ]
    if len({row["label"] for row in test}) < 2:
        raise DatasetError("The test set needs distress and no_distress sentences")
    copies = find_copies(
        test, project_rows() if others is None else others,
        config["near_duplicate_threshold"],
    )
    if copies:
        raise DatasetError(
            f"Too similar to existing project data: {', '.join(copies)}. "
            "Reject them in raw/ with a note"
        )
    if (processed / "manifest.json").exists() and (
        load_manifest(processed)["fingerprints"]["test"] != fingerprint(test)
    ):
        raise DatasetError(
            "A different test set was already frozen. Nothing was changed. Keep it: "
            "move processed/ and reports/ elsewhere and raise dataset_version"
        )
    write_rows(processed / "final.csv", settled["final"])
    save_splits({"test": test}, {
        "dataset_version": config["dataset_version"],
        "note": config["note"],
        "purpose": "Final evaluation only. Not for training or model selection.",
        "annotators": sorted(collection["annotators"]),
        "labels": dict(Counter(row["label"] for row in settled["final"])),
        "adjudicated": sum(
            row["review_status"] == "adjudicated" for row in settled["final"]
        ),
        "rejected": len(settled["rejected"]),
    }, processed)
    return settled


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    sheets = commands.add_parser("sheets", help="write one sheet per annotator")
    sheets.add_argument("annotators", nargs="+", metavar="A01")
    commands.add_parser("combine", help="combine finished sheets")
    options = parser.parse_args()
    config = load_config("external_validation")
    try:
        if options.command == "sheets":
            for path in make_sheets(options.annotators, config):
                print(f"Wrote annotations/{path.name}")
            return
        settled = combine(config)
    except DatasetError as error:
        raise SystemExit(str(error)) from None
    print(", ".join(f"{name}: {len(rows)}" for name, rows in settled.items()))
    if settled["disputed"] or settled["waiting"]:
        raise SystemExit(
            "Not frozen yet. Settle processed/to_adjudicate.csv as described in "
            "docs/external-validation.md, and finish any waiting sentences"
        )
    print("Frozen: processed/test.csv")


if __name__ == "__main__":
    main()
