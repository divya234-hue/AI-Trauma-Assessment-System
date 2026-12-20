"""Check the external sentences and annotations, and report on them.

    python -m ml.evaluation.report_external

Exits with an error code if something must be fixed. No input file is changed.
"""

import csv
from collections import Counter
from pathlib import Path
from string import Template

from ml.evaluation.analyze_errors import _table
from ml.evaluation.annotator_agreement import agreement, disagreements
from ml.training.prepare_external import settle
from ml.utils.annotations import COLUMNS, ERROR, EXTERNAL_DIR, load_collection
from ml.utils.dataset_loader import PROJECT_ROOT, DatasetError, load_config


TEMPLATE = EXTERNAL_DIR / "reports" / "report_template.md"
ISSUE_FIELDS = ("file", "line", "sample_id", "severity", "check", "message")
DISAGREEMENT_FIELDS = (
    "sample_id", "language", "scenario_category", "differs_in", "decisions"
)


def count_values(rows: list[dict], column: str, values: list[str]) -> list[int]:
    """Counts in the order of `values`, then everything else."""
    counts = Counter(row[column] for row in rows)
    known = [counts[value] for value in values]
    return [*known, len(rows) - sum(known)]


def write_report(collection: dict, config: dict) -> str:
    """Fill in the template. Every number comes from the files."""
    raw, annotators = collection["raw"], collection["annotators"]
    issues, labels = collection["issues"], config["labels"]
    has_errors = any(issue["severity"] == ERROR for issue in issues)
    # With errors, such as two rows with one ID, "final" would mean nothing.
    settled = None if has_errors else settle(collection, config["minimum_annotators"])
    final = settled["final"] if settled else []

    size = [["Sentences in raw/", len(raw)], ["Annotators", len(annotators)]]
    if settled:
        size += [
            ["Final label", len(final)],
            ["Waiting for annotators", len(settled["waiting"])],
            ["Disagreement to settle", len(settled["disputed"])],
            ["Rejected", len(settled["rejected"])],
        ]
        topics = _table(
            ["Topic", *labels],
            [
                [topic, *count_values(
                    [r for r in final if r["scenario_category"] == topic], "label", labels
                )[:-1]]
                for topic in config["scenario_categories"]
            ],
        )
    else:
        topics = "Not available until the validation errors are fixed."

    sheets = {f"Annotator {name}": rows for name, rows in annotators.items()}
    scores = agreement(annotators, config["languages"])
    if scores["groups"]:
        groups = scores["groups"] | scores["pairs"]
        agreed = _table(
            ["Sentences", "Labelled by all", "Same label", "Kappa", "Method"],
            [
                [
                    name, item["sentences"],
                    f"{item['all_agree']} ({item['all_agree'] / item['sentences']:.0%})"
                    if item["sentences"] else "–",
                    "–" if item["kappa"] is None else f"{item['kappa']:.3f}",
                    item["method"],
                ]
                for name, item in groups.items()
            ],
        )
    else:
        agreed = "Agreement needs annotation files from at least two annotators."

    files = {"raw/": raw, **sheets}
    if collection["adjudicated"]:
        files["Adjudication"] = collection["adjudicated"]
    checks = Counter((i["severity"], i["check"]) for i in issues)
    limitations = []
    if settled is None:
        limitations.append("- Validation errors are open, so other figures may be wrong.")
    elif settled["waiting"] or settled["disputed"]:
        limitations.append(
            "- Final labels are incomplete. The open sentences are often the hard ones."
        )
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        note=config["note"].strip(),
        dataset_version=config["dataset_version"],
        dataset_size=_table(["Item", "Count"], size),
        language_distribution=_table(
            ["Language", "Sentences"],
            list(zip([*config["languages"], "Missing or unsupported"],
                     count_values(raw, "language", config["languages"]))),
        ),
        label_distribution=_table(
            ["Source", *labels, "No valid label"],
            [[name, *count_values(rows, "label", labels)]
             for name, rows in [*sheets.items(), ("Final", final)]],
        ),
        topic_distribution=topics,
        agreement=agreed,
        missing_data="Empty cells per column. Labels and annotators are always empty in "
        "raw/, and notes are optional for most sentences.\n\n" + _table(
            ["Column", *files],
            [[column, *(sum(not row[column] for row in rows) for rows in files.values())]
             for column in COLUMNS],
        ),
        duplicates=_table(
            ["Kind", "Extra rows"],
            [
                ["Repeated sample ID", checks[ERROR, "duplicate_sample_id"]],
                ["Same words, ignoring case and punctuation",
                 checks[ERROR, "duplicate_text"]],
            ],
        ),
        problems=_table(
            ["Severity", "Check", "Count"],
            [[severity, check, n] for (severity, check), n in sorted(checks.items())],
        ) if checks else "None found.",
        limitations="\n".join(limitations),
    ).rstrip() + "\n"


def write_reports(
    collection: dict, config: dict, directory: Path = EXTERNAL_DIR / "reports"
) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    report = directory / "report.md"
    report.write_text(write_report(collection, config), encoding="utf-8", newline="\n")
    paths = [report]
    for name, fields, rows in (
        ("issues.csv", ISSUE_FIELDS, collection["issues"]),
        ("disagreements.csv", DISAGREEMENT_FIELDS,
         disagreements(collection["annotators"])),
    ):
        path = directory / name
        with path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        paths.append(path)
    return paths


def main() -> None:
    config = load_config("external_validation")
    try:
        collection = load_collection(config)
        paths = write_reports(collection, config)
    except DatasetError as error:
        raise SystemExit(str(error)) from None
    counts = Counter(issue["severity"] for issue in collection["issues"])
    print(
        f"{len(collection['raw'])} sentences, {len(collection['annotators'])} "
        f"annotators, {counts['error']} errors, {counts['warning']} warnings"
    )
    print(f"Report: {paths[0].relative_to(PROJECT_ROOT)}")
    if counts["error"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
