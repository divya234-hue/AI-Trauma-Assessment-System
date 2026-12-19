"""Train the TF-IDF + Logistic Regression baseline.

    python -m ml.training.train_baseline

Fits on the training split, chooses C on the validation split and leaves the
test split unused. The data is synthetic, so scores say nothing about real use.
"""

import hashlib
import json
import platform
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import FunctionTransformer

from ml.utils.dataset_loader import PROJECT_ROOT, Row, load_config
from ml.utils.preprocessing import clean_texts
from ml.utils.splitting import load_manifest, load_split


MODELS_DIR = PROJECT_ROOT / "ml" / "models"


def build_pipeline(config: dict, c: float) -> Pipeline:
    """Return an unfitted pipeline that accepts raw texts."""

    def vectorizer(settings: dict) -> TfidfVectorizer:
        return TfidfVectorizer(
            **{**settings, "ngram_range": tuple(settings["ngram_range"])}
        )

    return Pipeline([
        ("clean", FunctionTransformer(clean_texts)),
        ("features", FeatureUnion([
            ("word", vectorizer(config["word_tfidf"])),
            ("char", vectorizer(config["char_tfidf"])),
        ])),
        # scikit-learn 1.10 replaced C with alpha, which is 1 / C.
        ("classifier", LogisticRegression(
            **config["logistic_regression"], alpha=1 / c, random_state=config["seed"]
        )),
    ])


def score(pipeline: Pipeline, rows: list[Row], labels: list[str], positive: str) -> dict:
    """Measure predictions; confusion matrix rows are true labels."""
    truth = [row["label"] for row in rows]
    predicted = list(pipeline.predict([row["text"] for row in rows]))
    options = {"pos_label": positive, "zero_division": 0}
    by_language = {}
    for language in sorted({row["language"] for row in rows}):
        pairs = [
            (actual, guess) for row, actual, guess in zip(rows, truth, predicted)
            if row["language"] == language
        ]
        by_language[language] = {
            "rows": len(pairs),
            "accuracy": round(accuracy_score(*zip(*pairs)), 4),
        }
    return {
        "rows": len(rows),
        "accuracy": round(accuracy_score(truth, predicted), 4),
        "macro_f1": round(f1_score(truth, predicted, average="macro"), 4),
        "positive_precision": round(precision_score(truth, predicted, **options), 4),
        "positive_recall": round(recall_score(truth, predicted, **options), 4),
        "confusion_matrix": {
            "labels": labels,
            "counts": confusion_matrix(truth, predicted, labels=labels).tolist(),
        },
        "by_language": by_language,
    }


def train(
    config: dict,
    train_rows: list[Row],
    validation_rows: list[Row],
    labels: list[str],
    positive: str,
) -> tuple[Pipeline, dict]:
    """Fit one pipeline per C and return the best with its results."""
    texts = [row["text"] for row in train_rows]
    truth = [row["label"] for row in train_rows]
    best = None
    candidates = []
    for c in sorted(config["c_candidates"]):
        pipeline = build_pipeline(config, c)
        with warnings.catch_warnings():
            # A model that did not finish fitting must not be saved quietly.
            warnings.simplefilter("error", ConvergenceWarning)
            pipeline.fit(texts, truth)
        result = score(pipeline, validation_rows, labels, positive)
        candidates.append({
            "C": c, "accuracy": result["accuracy"], "macro_f1": result["macro_f1"]
        })
        if best is None or result["macro_f1"] > best[2]["macro_f1"]:
            best = c, pipeline, result

    chosen_c, pipeline, validation = best
    return pipeline, {
        "chosen_C": chosen_c,
        "candidates": candidates,
        "features": {
            name: len(part.vocabulary_)
            for name, part in pipeline.named_steps["features"].transformer_list
        },
        "train": score(pipeline, train_rows, labels, positive),
        "validation": validation,
    }


def save_model(pipeline: Pipeline, metadata: dict, directory: Path = MODELS_DIR) -> Path:
    """Write <model name>.joblib and a .json file that describes it."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{metadata['model_name']}.joblib"
    joblib.dump(pipeline, path, compress=3)
    details = {**metadata, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    path.with_suffix(".json").write_text(
        json.dumps(details, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    return path


def describe_training(config: dict, data: dict, manifest: dict, results: dict) -> dict:
    """Return the metadata that is saved next to a model."""
    return {
        "model_name": config["model_name"],
        "description": config["description"],
        "dataset_version": manifest["dataset_version"],
        "dataset_fingerprint": manifest["dataset_fingerprint"],
        "synthetic_data": manifest["synthetic"],
        "note": manifest["note"],
        "labels": data["labels"],
        "positive_label": data["positive_label"],
        "seed": config["seed"],
        "training_config": config,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "versions": {
            "python": platform.python_version(),
            "scikit-learn": sklearn.__version__,
        },
        "results": results,
    }


def print_training(metadata: dict, path: Path) -> None:
    results = metadata["results"]
    print(f"{metadata['model_name']} on {metadata['dataset_version']}")
    print(metadata["note"])
    for item in results["candidates"]:
        chosen = "  <- chosen" if item["C"] == results["chosen_C"] else ""
        print(f"  C={item['C']:<5} validation macro F1 {item['macro_f1']:.4f}{chosen}")
    for name in ("train", "validation"):
        result = results[name]
        print(
            f"  {name:<11}accuracy {result['accuracy']:.4f}  "
            f"macro F1 {result['macro_f1']:.4f}"
        )
    print(f"Saved: {path.relative_to(PROJECT_ROOT)}")


def main() -> None:
    config = load_config("baseline")
    data = load_config("data")
    manifest = load_manifest()
    pipeline, results = train(
        config, load_split("train"), load_split("validation"),
        data["labels"], data["positive_label"],
    )
    metadata = describe_training(config, data, manifest, results)
    print_training(metadata, save_model(pipeline, metadata))


if __name__ == "__main__":
    main()
