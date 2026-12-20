"""Final evaluation of both models, with calibration, on the fresh test set.

    .venv-ml/Scripts/python.exe -m ml.evaluation.evaluate_calibration

Run it once, after every choice has been made. Afterwards version 4 is used up:
a later experiment needs a new test set. All data is synthetic.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from ml.evaluation.analyze_errors import _table
from ml.training.fit_calibration import calibration_path
from ml.training.prepare_test_v4 import TEST_DIR
from ml.utils.calibration import (
    apply_calibration,
    calibration_scores,
    load_calibration,
    reliability,
    selective_scores,
)
from ml.utils.dataset_loader import PROJECT_ROOT, DatasetError, Row, load_config
from ml.utils.models import BASELINE, LOADERS, TITLES, TRANSFORMER
from ml.utils.run_log import log_run
from ml.utils.splitting import load_manifest, load_split


REPORT_DIR = PROJECT_ROOT / "ml" / "reports" / "calibration_v1"


def evaluate_model(
    raw: np.ndarray, rows: list[Row], calibration: dict, labels: list[str],
    positive: str, bins: int,
) -> dict:
    """Score one model before and after calibration, and with abstention."""
    # Imported here because this module needs PyTorch; the report code does not.
    from ml.evaluation.evaluate_transformer import make_records, score

    truth = np.array([row["label"] == positive for row in rows])
    languages = np.array([row["language"] for row in rows])
    calibrated = apply_calibration(calibration, raw)
    threshold = calibration["uncertain_below"]
    columns = np.column_stack([
        calibrated if label == positive else 1 - calibrated for label in labels
    ])
    records = make_records(rows, columns, labels, positive)
    return {
        "records": records,
        **score(records, labels, positive),
        "calibration": {
            "method": calibration["method"],
            "accuracy_before": float(np.mean((raw >= 0.5) == truth)),
            "before": calibration_scores(truth, raw, bins),
            "after": calibration_scores(truth, calibrated, bins),
            "reliability_before": reliability(truth, raw, bins),
            "reliability_after": reliability(truth, calibrated, bins),
        },
        "abstention": {
            "All": selective_scores(truth, calibrated, threshold),
            **{
                str(name): selective_scores(
                    truth[languages == name], calibrated[languages == name], threshold
                )
                for name in np.unique(languages)
            },
        },
    }


def write_summary(result: dict) -> str:
    """Describe the results. Every number comes from `result`."""
    models = result["models"]
    titles = [TITLES[name] for name in models]

    def rate(value: float | None) -> str:
        return "—" if value is None else f"{value:.3f}"

    measures = {
        "Accuracy": lambda m: rate(m["metrics"]["accuracy"]),
        "Accuracy before calibration": lambda m: rate(m["calibration"]["accuracy_before"]),
        "Accuracy, 95% range": lambda m: (
            f"{m['metrics']['accuracy_low']:.2f}–{m['metrics']['accuracy_high']:.2f}"
        ),
        "Macro precision": lambda m: rate(m["metrics"]["macro_precision"]),
        "Macro recall": lambda m: rate(m["metrics"]["macro_recall"]),
        "Macro F1": lambda m: rate(m["metrics"]["macro_f1"]),
        "Contrast pairs with both right": lambda m: (
            f"{m['contrast_pairs']['both_correct']} of {m['contrast_pairs']['pairs']}"
        ),
    }
    comparison = result["comparison"]
    parts = [
        "# Calibration experiment: final evaluation",
        "**All data is synthetic:** fictional sentences written by an AI assistant and "
        "not reviewed by experts. The labels are not diagnoses, and these results do "
        "not show clinical or real-world accuracy.",
        f"{result['rows']} sentences from `{result['dataset_version']}`, frozen before "
        "any calibration was fitted. Created by `python -m "
        "ml.evaluation.evaluate_calibration`. This set is now used up.",
        "## Scores on identical rows",
        _table(
            ["Measure", *titles],
            [[name, *map(pick, models.values())] for name, pick in measures.items()],
        ),
        f"MuRIL's accuracy differs by {100 * comparison['accuracy_difference']:+.1f} "
        f"points (95% range {100 * comparison['difference_low']:+.1f} to "
        f"{100 * comparison['difference_high']:+.1f}).",
        "## By language",
        _table(
            ["Language", *(f"{title}: accuracy / macro F1" for title in titles)],
            [
                [language, *(
                    f"{rate(m['languages'][language]['accuracy'])} / "
                    f"{rate(m['languages'][language]['macro_f1'])}"
                    for m in models.values()
                )]
                for language in next(iter(models.values()))["languages"]
            ],
        ),
        "## Confusion matrices",
    ]
    for name, model in models.items():
        matrix = model["metrics"]["confusion_matrix"]
        parts += [f"**{TITLES[name]}**", _table(
            ["Actual", *(f"Predicted `{label}`" for label in matrix["labels"])],
            [
                [f"`{label}`", *counts]
                for label, counts in zip(matrix["labels"], matrix["counts"])
            ],
        )]
    parts += [
        "## Calibration",
        "Lower is better. ECE is the average gap between confidence and accuracy.",
        _table(
            ["Model", "Method", "Log loss", "Brier score", "ECE"],
            [
                [TITLES[name], m["calibration"]["method"], *(
                    f"{rate(m['calibration']['before'][key])} → "
                    f"{rate(m['calibration']['after'][key])}"
                    for key in ("log_loss", "brier_score", "expected_calibration_error")
                )]
                for name, m in models.items()
            ],
        ),
        "## Abstention",
        "Below its threshold a model says “uncertain” instead of giving a label.",
        _table(
            ["Model", "Language", "Threshold", "Rows kept", "Accuracy when kept",
             "Accuracy when uncertain"],
            [
                [TITLES[name], language, f"{s['threshold']:.2f}",
                 f"{s['kept_rows']} ({s['coverage']:.0%})",
                 rate(s["accuracy_when_kept"]), rate(s["accuracy_when_uncertain"])]
                for name, m in models.items() for language, s in m["abstention"].items()
            ],
        ),
    ]
    return "\n\n".join(parts) + "\n"


def _rounded(value):
    if isinstance(value, dict):
        return {key: _rounded(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_rounded(item) for item in value]
    return round(value, 4) if isinstance(value, float) else value


def write_reports(result: dict, directory: Path = REPORT_DIR) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    records = {name: model["records"] for name, model in result["models"].items()}
    predictions = directory / "predictions.csv"
    # The byte order mark makes Excel show Hindi correctly.
    with predictions.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow([
            "scenario_id", "text", "language", "actual_label",
            *(f"{name}_{field}" for name in records
              for field in ("label", "calibrated_distress_probability")),
        ])
        for group in zip(*records.values()):
            first = group[0]
            writer.writerow([
                first["scenario_id"], first["text"], first["language"], first["label"],
                *(value for record in group for value in
                  (record["predicted"], round(record["distress_probability"], 4))),
            ])
    scores = {**result, "models": {
        name: {key: value for key, value in model.items() if key != "records"}
        for name, model in result["models"].items()
    }}
    metrics, summary = directory / "metrics.json", directory / "summary.md"
    metrics.write_text(
        json.dumps(_rounded(scores), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    summary.write_text(write_summary(result), encoding="utf-8", newline="\n")
    return [predictions, metrics, summary]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--repeat", action="store_true",
        help="recreate the reports; never use this to choose between settings",
    )
    repeat = parser.parse_args().repeat
    if (REPORT_DIR / "metrics.json").exists() and not repeat:
        raise SystemExit(
            "This test set is used up. Write a new one for a new experiment, or add "
            "--repeat to recreate the same reports."
        )
    from ml.evaluation.evaluate_baseline_v2 import compare

    config, data = load_config("calibration"), load_config("data_v2")
    saved = load_calibration(calibration_path(config))
    manifest, rows = load_manifest(TEST_DIR), load_split("test", TEST_DIR)
    models = {}
    for name, load in LOADERS.items():
        model = load()
        calibration = saved["models"][name]
        if model.metadata["sha256"] != calibration["model_sha256"]:
            raise DatasetError(f"The calibration belongs to another {name} model")
        models[name] = evaluate_model(
            np.asarray(model.predict([row["text"] for row in rows])), rows, calibration,
            data["labels"], data["positive_label"], config["calibration_bins"],
        )
    result = {
        "data": "synthetic",
        "dataset_version": manifest["dataset_version"],
        "dataset_fingerprint": manifest["dataset_fingerprint"],
        "calibration_name": saved["calibration_name"],
        "rows": len(rows),
        "models": models,
        "comparison": compare(
            models[BASELINE]["records"], models[TRANSFORMER]["records"]
        ),
    }
    paths = write_reports(result)
    log_run("evaluate_calibration", config, {
        name: {"accuracy": round(m["metrics"]["accuracy"], 4),
               "macro_f1": round(m["metrics"]["macro_f1"], 4)}
        for name, m in models.items()
    }, paths)
    print(f"Saved: {REPORT_DIR.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
