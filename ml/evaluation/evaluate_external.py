"""Evaluate MuRIL, and the TF-IDF baseline beside it, on the external test set.

    .venv-ml/Scripts/python.exe -m ml.evaluation.evaluate_external

Run it once, after the labels are frozen. Both models are only read. The results
describe fictional sentences, not clinical or real-world accuracy.
"""

import json
from pathlib import Path

from sklearn.metrics import classification_report, confusion_matrix

from ml.evaluation.analyze_errors import CORRECT, _table, measure
from ml.evaluation.evaluate_baseline_v2 import compare, metrics
from ml.evaluation.evaluate_transformer import BASELINE, TRANSFORMER, make_records
from ml.inference.predictor import load_model
from ml.inference.transformer_predictor import load_transformer
from ml.training.train_baseline_v2 import model_path
from ml.utils.annotations import EXTERNAL_DIR, has_negation
from ml.utils.dataset_loader import PROJECT_ROOT, DatasetError, Row, load_config
from ml.utils.splitting import load_manifest, load_split


def score(records: list[dict], labels: list[str], positive: str) -> dict:
    actual = [record["label"] for record in records]
    predicted = [record["predicted"] for record in records]
    groups = {"All": records}
    for language in sorted({record["language"] for record in records}):
        groups[language] = [r for r in records if r["language"] == language]
    for name, wanted in (("With negation", True), ("Without negation", False)):
        groups[name] = [r for r in records if has_negation(r["text"]) == wanted]
    return {
        "metrics": metrics({
            "labels": labels,
            "measures": {"All": measure(records, positive, seed=42)},
            "classification": classification_report(
                actual, predicted, labels=labels, output_dict=True, zero_division=0
            ),
            "confusion": {
                "All": confusion_matrix(actual, predicted, labels=labels).tolist()
            },
        }),
        # Counts only: a small group may lack a label, and then F1 has no meaning.
        "groups": {
            name: {
                "rows": len(items),
                "correct": sum(r["category"] == CORRECT for r in items),
            }
            for name, items in groups.items()
        },
        "errors": [
            {"sample_id": r["scenario_id"], "language": r["language"],
             "category": r["category"]}
            for r in records if r["category"] != CORRECT
        ],
    }


def evaluate(models: dict, rows: list[Row], labels: list[str], positive: str) -> dict:
    """`models` maps a name to a function from texts to one column per label."""
    if {row["label"] for row in rows} != set(labels):
        raise DatasetError("The test set needs sentences of both labels")
    texts = [row["text"] for row in rows]
    records = {
        name: make_records(rows, predict(texts), labels, positive)
        for name, predict in models.items()
    }
    return {
        **{name: score(items, labels, positive) for name, items in records.items()},
        "comparison": compare(records[BASELINE], records[TRANSFORMER]),
    }


def write_summary(result: dict, manifest: dict) -> str:
    titles = {TRANSFORMER: "MuRIL", BASELINE: "TF-IDF baseline (version 2)"}
    both = [result[name] for name in titles]
    comparison = result["comparison"]
    matrix = result[TRANSFORMER]["metrics"]["confusion_matrix"]
    errors = result[TRANSFORMER]["errors"]
    parts = [
        "# External validation: evaluation",
        f"{manifest['note']} **These results do not show clinical or real-world "
        "accuracy.**",
        f"Dataset: `{manifest['dataset_version']}`, {comparison['rows']} sentences. "
        f"{manifest['labels'].get('ambiguous', 0)} ambiguous sentences are not scored, "
        f"because the models have no such label, and {manifest['rejected']} were "
        "rejected. Both leave the set easier than everyday language.",
        _table(
            ["Measure", *titles.values()],
            [
                [label, *(f"{item['metrics'][key]:.3f}" for item in both)]
                for label, key in (
                    ("Accuracy", "accuracy"), ("Macro F1", "macro_f1"),
                    ("Precision, distress", "distress_precision"),
                    ("Recall, distress", "distress_recall"),
                )
            ]
            + [
                ["Accuracy, 95% range", *(
                    f"{m['accuracy_low']:.2f}–{m['accuracy_high']:.2f}"
                    for m in (item["metrics"] for item in both)
                )],
                *([label, *(item["metrics"][key] for item in both)]
                  for label, key in (("False positives", "false_positives"),
                                     ("False negatives", "false_negatives"))),
            ],
        ),
        f"MuRIL's accuracy differs by {100 * comparison['accuracy_difference']:+.1f} "
        f"points (95% range {100 * comparison['difference_low']:+.1f} to "
        f"{100 * comparison['difference_high']:+.1f}).",
        "## MuRIL: confusion matrix",
        _table(
            ["Actual", *(f"Predicted {label}" for label in matrix["labels"])],
            [[label, *row] for label, row in zip(matrix["labels"], matrix["counts"])],
        ),
        "## Correct by group",
        _table(
            ["Group", *titles.values()],
            [
                [group, *(f"{g['correct']} of {g['rows']}"
                          for item in both for g in [item["groups"][group]])]
                for group in result[TRANSFORMER]["groups"]
            ],
        ),
        f"## MuRIL errors ({len(errors)})",
        _table(["Sample", "Language", "Error"], [list(e.values()) for e in errors])
        if errors else "None.",
    ]
    return "\n\n".join(parts) + "\n"


def write_reports(
    result: dict, manifest: dict, directory: Path = EXTERNAL_DIR / "reports"
) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    contents = {
        "evaluation.md": write_summary(result, manifest),
        "evaluation.json": json.dumps({"manifest": manifest, **result}, indent=2) + "\n",
    }
    for name, text in contents.items():
        (directory / name).write_text(text, encoding="utf-8", newline="\n")
    return [directory / name for name in contents]


def main() -> None:
    directory = EXTERNAL_DIR / "processed"
    if not (directory / "manifest.json").is_file():
        raise SystemExit(
            "No frozen test set. Run: python -m ml.training.prepare_external combine"
        )
    try:
        rows = load_split("test", directory)
    except DatasetError:
        raise SystemExit(
            "processed/test.csv was changed after it was frozen. "
            "Restore it; do not evaluate on an edited test set"
        ) from None
    baseline, transformer = load_model(model_path()), load_transformer()
    labels = transformer.metadata["labels"]
    positive = load_config("external_validation")["model_labels"]["distress"]
    columns = [list(baseline.pipeline.classes_).index(label) for label in labels]
    result = evaluate(
        {
            BASELINE: lambda texts: baseline.pipeline.predict_proba(texts)[:, columns],
            TRANSFORMER: transformer.predict_proba,
        },
        rows, labels, positive,
    )
    paths = write_reports(result, load_manifest(directory))
    for name in (TRANSFORMER, BASELINE):
        scores = result[name]["metrics"]
        print(f"{name:<12} accuracy {scores['accuracy']:.4f}  macro F1 {scores['macro_f1']:.4f}")
    print(f"Report: {paths[0].relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
