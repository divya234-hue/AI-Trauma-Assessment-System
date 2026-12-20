"""Turn raw model scores into better probabilities, and know when to abstain.

Works on the probability of the positive label and needs only NumPy and SciPy, so
the app can apply a saved calibration without PyTorch.
"""

import json
import random
from pathlib import Path

import numpy as np
from scipy.optimize import minimize, minimize_scalar
from scipy.special import expit, logit


_LIMIT = 1e-7


def _logits(probabilities) -> np.ndarray:
    return logit(np.clip(np.asarray(probabilities, dtype=float), _LIMIT, 1 - _LIMIT))


def apply_calibration(parameters: dict, probabilities) -> np.ndarray:
    """Return calibrated probabilities of the positive label."""
    values = _logits(probabilities)
    return expit(parameters["slope"] * values + parameters["intercept"])


def log_loss(truth, probabilities) -> float:
    values = np.clip(np.asarray(probabilities, dtype=float), _LIMIT, 1 - _LIMIT)
    truth = np.asarray(truth, dtype=bool)
    return float(-np.mean(np.where(truth, np.log(values), np.log(1 - values))))


def fit_calibration(method: str, truth, probabilities) -> dict:
    """Fit on held-out rows. Every method is a line through the log-odds."""
    if method == "none":
        return {"method": method, "slope": 1.0, "intercept": 0.0}
    values = _logits(probabilities)
    if method == "temperature":
        # One number: it changes confidence and never changes a label.
        found = minimize_scalar(
            lambda log_slope: log_loss(truth, expit(np.exp(log_slope) * values)),
            bounds=(-4, 4), method="bounded",
        )
        return {"method": method, "slope": float(np.exp(found.x)), "intercept": 0.0}
    if method == "platt":
        found = minimize(
            lambda line: log_loss(truth, expit(line[0] * values + line[1])),
            x0=(1.0, 0.0), method="Nelder-Mead",
        )
        return {
            "method": method, "slope": float(found.x[0]), "intercept": float(found.x[1])
        }
    raise ValueError(f"Unknown calibration method: {method}")


def make_folds(scenarios: list[str], count: int, seed: int) -> np.ndarray:
    """Give each row a fold number; translations of one sentence stay together."""
    names = sorted(set(scenarios))
    random.Random(seed).shuffle(names)
    fold = {name: index % count for index, name in enumerate(names)}
    return np.array([fold[name] for name in scenarios])


def cross_fit(method: str, truth, probabilities, folds: np.ndarray) -> np.ndarray:
    """Calibrate each fold with parameters fitted on the other folds."""
    truth, probabilities = np.asarray(truth, bool), np.asarray(probabilities, float)
    result = np.empty(len(truth))
    for fold in np.unique(folds):
        held_out = folds == fold
        parameters = fit_calibration(method, truth[~held_out], probabilities[~held_out])
        result[held_out] = apply_calibration(parameters, probabilities[held_out])
    return result


def reliability(truth, probabilities, bins: int) -> list[dict]:
    """Per confidence bin: how sure the model was and how often it was right."""
    truth, probabilities = np.asarray(truth, bool), np.asarray(probabilities, float)
    confidence = np.maximum(probabilities, 1 - probabilities)
    correct = (probabilities >= 0.5) == truth
    # Two labels, so confidence is never below one half.
    edges = np.linspace(0.5, 1, bins + 1)
    index = np.clip(np.digitize(confidence, edges) - 1, 0, bins - 1)
    return [
        {
            "from": float(edges[i]), "to": float(edges[i + 1]),
            "rows": int(chosen.sum()),
            "mean_confidence": float(confidence[chosen].mean()),
            "accuracy": float(correct[chosen].mean()),
        }
        for i in range(bins)
        if (chosen := index == i).any()
    ]


def calibration_scores(truth, probabilities, bins: int) -> dict:
    """Lower is better for every value."""
    truth, probabilities = np.asarray(truth, bool), np.asarray(probabilities, float)
    table = reliability(truth, probabilities, bins)
    return {
        "log_loss": log_loss(truth, probabilities),
        "brier_score": float(np.mean((probabilities - truth) ** 2)),
        "expected_calibration_error": float(sum(
            item["rows"] * abs(item["mean_confidence"] - item["accuracy"])
            for item in table
        ) / len(truth)),
    }


def selective_scores(truth, probabilities, threshold: float) -> dict:
    """Accuracy on the rows the model keeps when it may say "uncertain"."""
    truth, probabilities = np.asarray(truth, bool), np.asarray(probabilities, float)
    kept = np.maximum(probabilities, 1 - probabilities) >= threshold
    correct = (probabilities >= 0.5) == truth
    return {
        "threshold": threshold,
        "kept_rows": int(kept.sum()),
        "coverage": float(kept.mean()),
        "accuracy_when_kept": float(correct[kept].mean()) if kept.any() else None,
        "accuracy_when_uncertain": (
            float(correct[~kept].mean()) if (~kept).any() else None
        ),
    }


def choose_threshold(truth, probabilities, settings: dict) -> tuple[float, list[dict]]:
    """Smallest threshold that reaches the target accuracy.

    If none does while keeping enough rows, the most accurate one is used.
    """
    table = [
        selective_scores(truth, probabilities, threshold)
        for threshold in sorted(settings["thresholds"])
    ]
    allowed = [
        row for row in table
        if row["kept_rows"] and row["coverage"] >= settings["minimum_coverage"]
    ]
    for row in allowed:
        if row["accuracy_when_kept"] >= settings["target_accuracy"]:
            return row["threshold"], table
    best = max(allowed, key=lambda row: row["accuracy_when_kept"], default=table[0])
    return best["threshold"], table


def load_calibration(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
