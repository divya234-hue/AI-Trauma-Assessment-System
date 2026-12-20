"""Use a trained baseline on one text.

    from ml.inference.predictor import predict_text
    predict_text("I don't feel safe at home.")

An experiment on synthetic data. The app shows it only on request, and its output
must never decide severity, emergency status or anything about a person.
"""

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import joblib
from sklearn.pipeline import Pipeline

from ml.training.train_baseline import MODELS_DIR
from ml.utils.dataset_loader import load_config
from ml.utils.preprocessing import clean_text


class ModelError(RuntimeError):
    """The model cannot be loaded; the message says what to do."""


@dataclass(frozen=True)
class LoadedModel:
    pipeline: Pipeline
    metadata: dict


def load_model(path: str | Path | None = None) -> LoadedModel:
    """Load a saved model, by default the one named in ml/configs/baseline.yaml.

    Only load models you trained yourself: opening a joblib file can run code.
    The checksum finds damaged or mismatched files, not malicious ones.
    """
    path = Path(path or MODELS_DIR / f"{load_config('baseline')['model_name']}.joblib")
    details = path.with_suffix(".json")
    if not path.is_file() or not details.is_file():
        raise ModelError(
            f"No trained model at {path}. Run: python -m ml.training.train_baseline"
        )
    metadata = json.loads(details.read_text(encoding="utf-8"))
    if hashlib.sha256(path.read_bytes()).hexdigest() != metadata["sha256"]:
        raise ModelError(
            f"{path.name} does not match {details.name}. "
            "Run: python -m ml.training.train_baseline"
        )
    return LoadedModel(joblib.load(path), metadata)


@lru_cache(maxsize=1)
def _default_model() -> LoadedModel:
    return load_model()


def predict_text(text: str, model: LoadedModel | None = None) -> dict:
    """Return the label, the probability of each label and the model name.

    Without a model, the default one is loaded once and reused. Text that is
    empty, or has nothing the model saw in training, gets no label: a guess
    would look like a real result.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    model = model or _default_model()
    result = {
        "label": None,
        "probabilities": None,
        "model_name": model.metadata["model_name"],
        "message": None,
    }
    if not clean_text(text):
        return {**result, "message": "The text is empty."}
    if model.pipeline[:-1].transform([text]).nnz == 0:
        return {**result, "message": "The text has nothing the model recognizes."}

    values = model.pipeline.predict_proba([text])[0]
    probabilities = {
        str(label): float(value)
        for label, value in zip(model.pipeline.classes_, values)
    }
    return {
        **result,
        "label": max(probabilities, key=probabilities.get),
        "probabilities": probabilities,
    }
