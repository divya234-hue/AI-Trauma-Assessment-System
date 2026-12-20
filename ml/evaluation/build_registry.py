"""Collect every model, dataset and evaluation in one place.

    python -m ml.evaluation.build_registry

Only reads what training and evaluation already saved; no model is run and no
number is recalculated. The app shows ml/reports/registry.json.
"""

import json
from pathlib import Path

from ml.evaluation.analyze_errors import _table
from ml.evaluation.evaluate_calibration import REPORT_DIR as CALIBRATION_DIR
from ml.training.fit_calibration import calibration_path
from ml.training.train_baseline import MODELS_DIR
from ml.training.train_baseline_v2 import model_path
from ml.utils.dataset_loader import PROJECT_ROOT
from ml.utils.models import BASELINE, TITLES, TRANSFORMER
from ml.utils.run_log import read_runs


REPORTS = PROJECT_ROOT / "ml" / "reports"
DATA = PROJECT_ROOT / "ml" / "data"
REGISTRY = REPORTS / "registry.json"
COMPARISON = REPORTS / "comparison.md"

BASELINE_V1 = "baseline_v1"
NAMES = {BASELINE_V1: "TF-IDF + logistic regression, version 1", **TITLES}
MODEL_FILES = {
    BASELINE_V1: MODELS_DIR / "baseline-tfidf-logreg.json",
    BASELINE: model_path().with_suffix(".json"),
    TRANSFORMER: MODELS_DIR / "transformer_v1" / "experiment.json",
}
DATASETS = {
    "splits": "Version 1 training, validation and test",
    "splits_v2": "Version 2 training and validation",
    "test_v2": "Test set for the version 2 baseline",
    "test_v3": "Test set for MuRIL",
    "test_v4": "Test set for the calibration experiment",
}
_B2, _T1 = REPORTS / "baseline_v2" / "metrics.json", REPORTS / "transformer_v1"
# (dataset, report, path inside it, our name for each model in the report)
EVALUATIONS = [
    ("test_v2", _B2, ("independent_test",),
     {BASELINE_V1: "version_1", BASELINE: "version_2"}),
    ("test_v3", _T1 / "metrics.json", ("final_test",),
     {BASELINE: BASELINE, TRANSFORMER: TRANSFORMER}),
    ("test_v4", CALIBRATION_DIR / "metrics.json", ("models",),
     {BASELINE: BASELINE, TRANSFORMER: TRANSFORMER}),
]
_SCORES = ("accuracy", "accuracy_low", "accuracy_high", "macro_precision",
           "macro_recall", "macro_f1", "false_positives", "false_negatives")


def _read(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def _models() -> list[dict]:
    found = []
    for name, path in MODEL_FILES.items():
        if (details := _read(path)) is None:
            continue
        found.append({
            "id": name,
            "title": NAMES[name],
            **{key: details.get(key) for key in (
                "model_name", "dataset_version", "dataset_fingerprint", "seed",
                "trained_at", "versions", "sha256",
            )},
        })
    return found


def _evaluations() -> list[dict]:
    found = []
    for dataset, path, inside, names in EVALUATIONS:
        report, manifest = _read(path), _read(DATA / dataset / "manifest.json")
        if report is None or manifest is None:
            continue
        for key in inside:
            report = report[key]
        models = {}
        for name, key in names.items():
            saved = report[key]
            models[name] = {
                "title": NAMES[name],
                **{score: saved["metrics"][score] for score in _SCORES},
                "confusion_matrix": saved["metrics"]["confusion_matrix"],
                "languages": {
                    language: {score: values[score] for score in ("accuracy", "macro_f1")}
                    for language, values in saved["languages"].items()
                },
                "contrast_pairs": saved["contrast_pairs"],
                **{part: saved[part] for part in ("calibration", "abstention")
                   if part in saved},
            }
        found.append({
            "dataset": dataset,
            "title": DATASETS[dataset],
            "dataset_version": manifest["dataset_version"],
            "dataset_fingerprint": manifest["dataset_fingerprint"],
            "rows": manifest["statistics"]["rows"],
            # Errors on it have been read, so it cannot choose or judge again.
            "used_up": True,
            "report": path.relative_to(PROJECT_ROOT).as_posix(),
            "models": models,
        })
    return found


def build() -> dict:
    datasets = []
    for name, title in DATASETS.items():
        manifest = _read(DATA / name / "manifest.json")
        if manifest:
            datasets.append({
                "id": name, "title": title,
                **{key: manifest[key] for key in
                   ("dataset_version", "dataset_fingerprint", "rows")},
            })
    calibration = _read(calibration_path())
    return {
        "data": "synthetic",
        "note": "Synthetic demonstration data: fictional sentences written by an AI "
        "assistant, not reviewed by experts. Not clinical accuracy.",
        "models": _models(),
        "datasets": datasets,
        "evaluations": _evaluations(),
        "calibration": calibration and {
            "name": calibration["calibration_name"],
            "fitted_on": calibration["fitted_on"],
            "models": {
                name: {key: model[key] for key in ("method", "uncertain_below")}
                for name, model in calibration["models"].items()
            },
        },
        "speed": _read(_T1 / "benchmark.json"),
        "runs": [
            {key: run[key] for key in ("run", "finished_at", "seed", "results")}
            for run in read_runs()
        ],
    }


def write_comparison(registry: dict) -> str:
    parts = [
        "# Model comparison",
        f"**{registry['note']}** Created by `python -m ml.evaluation.build_registry` "
        "from saved reports.",
        "Scores from different test sets cannot be compared with each other: the "
        "sentences differ. Compare models inside one table.",
    ]
    for item in registry["evaluations"]:
        parts += [
            f"## {item['title']} ({item['rows']} sentences)",
            f"`{item['dataset_version']}`, fingerprint `{item['dataset_fingerprint']}`. "
            f"Source: `{item['report']}`. Used up.",
            _table(
                ["Model", "Accuracy (95% range)", "Macro precision", "Macro recall",
                 "Macro F1", *(f"{name} F1" for name in ("English", "Hindi", "Hinglish"))],
                [
                    [
                        m["title"],
                        f"{m['accuracy']:.3f} ({m['accuracy_low']:.2f}–"
                        f"{m['accuracy_high']:.2f})",
                        *(f"{m[key]:.3f}" for key in
                          ("macro_precision", "macro_recall", "macro_f1")),
                        *(f"{m['languages'][name]['macro_f1']:.3f}"
                          for name in ("English", "Hindi", "Hinglish")),
                    ]
                    for m in item["models"].values()
                ],
            ),
        ]
    parts += [
        "## Models",
        _table(
            ["Model", "Training data", "Seed", "Trained", "Checksum"],
            [
                [m["title"], f"`{m['dataset_version']}` `{m['dataset_fingerprint']}`",
                 m["seed"], (m["trained_at"] or "")[:10], f"`{m['sha256'][:12]}`"]
                for m in registry["models"]
            ],
        ),
    ]
    return "\n\n".join(parts) + "\n"


def main() -> None:
    registry = build()
    REGISTRY.write_text(
        json.dumps(registry, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    COMPARISON.write_text(write_comparison(registry), encoding="utf-8", newline="\n")
    print(f"{len(registry['models'])} models, {len(registry['evaluations'])} evaluations")
    print(f"Saved: {REGISTRY.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
