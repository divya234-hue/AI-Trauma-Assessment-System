"""Choose a calibration and an abstention threshold for each trained model.

    .venv-ml/Scripts/python.exe -m ml.training.fit_calibration

Reads version 2 validation only. The models themselves are not changed.
Validation also chose the models, so its scores are slightly favourable; the
fresh test set gives the final answer (ml.evaluation.evaluate_calibration).
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from ml.training.prepare_data_v2 import SPLITS_DIR
from ml.training.train_baseline import MODELS_DIR
from ml.utils.calibration import (
    calibration_scores,
    choose_threshold,
    cross_fit,
    fit_calibration,
    make_folds,
)
from ml.utils.dataset_loader import PROJECT_ROOT, DatasetError, Row, load_config
from ml.utils.models import LOADERS
from ml.utils.run_log import log_run
from ml.utils.splitting import load_manifest, load_split


def calibration_path(config: dict | None = None) -> Path:
    name = (config or load_config("calibration"))["calibration_name"]
    return MODELS_DIR / f"{name}.json"


def calibrate(predict, rows: list[Row], positive: str, config: dict) -> dict:
    """Compare the methods by cross-fitting and refit the best on every row."""
    truth = [row["label"] == positive for row in rows]
    raw = predict([row["text"] for row in rows])
    folds = make_folds(
        [row["scenario_id"] for row in rows], config["folds"], config["seed"]
    )
    candidates, fitted = [], {}
    for method in config["methods"]:
        fitted[method] = cross_fit(method, truth, raw, folds)
        candidates.append({
            "method": method,
            **calibration_scores(truth, fitted[method], config["calibration_bins"]),
        })
    chosen = min(candidates, key=lambda item: item["log_loss"])["method"]
    threshold, table = choose_threshold(truth, fitted[chosen], config)
    return {
        **fit_calibration(chosen, truth, raw),
        "uncertain_below": threshold,
        "validation": {"candidates": candidates, "thresholds": table},
    }


def main() -> None:
    config, data = load_config("calibration"), load_config("data_v2")
    manifest = load_manifest(SPLITS_DIR)
    rows = load_split("validation", SPLITS_DIR)
    models = {}
    for name, load in LOADERS.items():
        model = load()
        metadata = model.metadata
        if metadata["dataset_fingerprint"] != manifest["dataset_fingerprint"]:
            raise DatasetError(f"{metadata['model_name']} was trained on different data")
        models[name] = {
            "model_name": metadata["model_name"],
            "model_sha256": metadata["sha256"],
            **calibrate(model.predict, rows, data["positive_label"], config),
        }
        result = models[name]
        print(f"{metadata['model_name']}: {result['method']}, "
              f"uncertain below {result['uncertain_below']}")
        for item in result["validation"]["candidates"]:
            print(f"  {item['method']:<12} log loss {item['log_loss']:.4f}  "
                  f"ECE {item['expected_calibration_error']:.4f}")
    result = {
        "calibration_name": config["calibration_name"],
        "fitted_on": f"{manifest['dataset_version']} validation ({len(rows)} rows)",
        "dataset_fingerprint": manifest["dataset_fingerprint"],
        "fitted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "config": config,
        "models": models,
    }
    path = calibration_path(config)
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    log_run("fit_calibration", config, {
        name: {"method": m["method"], "uncertain_below": m["uncertain_below"]}
        for name, m in models.items()
    }, [path])
    print(f"Saved: {path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
