"""Use the fine-tuned transformer on one text.

    from ml.inference.transformer_predictor import load_transformer, predict_text
    predict_text("I don't feel safe at home.", load_transformer())

An experiment on synthetic data. The app shows it only on request, and its output
must never decide severity, emergency status or anything about a person. Needs the
separate environment described in docs/ml-transformer-experiment.md.
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import ml.utils.transformer_setup  # noqa: F401  (must come before torch)
import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from ml.inference.predictor import ModelError
from ml.training.train_transformer import (
    METADATA_FILE,
    MODEL_DIR,
    WEIGHTS_FILE,
    predict_probabilities,
)
from ml.utils.preprocessing import clean_text


@dataclass(frozen=True)
class LoadedTransformer:
    model: torch.nn.Module
    tokenizer: object
    metadata: dict

    def predict_proba(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """Return one row per text, with columns in the order of the labels."""
        return predict_probabilities(
            self.model, self.tokenizer, texts, self.metadata["max_length"], batch_size
        )


def load_transformer(
    directory: str | Path = MODEL_DIR, device: str | None = None
) -> LoadedTransformer:
    """Load a saved checkpoint from disk. Nothing is downloaded."""
    directory = Path(directory)
    details, weights = directory / METADATA_FILE, directory / WEIGHTS_FILE
    if not details.is_file() or not weights.is_file():
        raise ModelError(
            f"No trained transformer in {directory}. "
            "Run: python -m ml.training.train_transformer"
        )
    metadata = json.loads(details.read_text(encoding="utf-8"))
    with weights.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != metadata["sha256"]:
            raise ModelError(f"{weights} does not match {details.name}")
    tokenizer = AutoTokenizer.from_pretrained(directory, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        directory, local_files_only=True, attn_implementation="eager",
        dtype=torch.float32,
    )
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    return LoadedTransformer(model.to(device).eval(), tokenizer, metadata)


def predict_text(text: str, model: LoadedTransformer) -> dict:
    """Return the same fields as the baseline's `predict_text`.

    Empty text, and text in which no part is known to the tokenizer, gets no
    label: a guess would look like a real result.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    result = {
        "label": None,
        "probabilities": None,
        "model_name": model.metadata["model_name"],
        "message": None,
    }
    cleaned = clean_text(text)
    if not cleaned:
        return {**result, "message": "The text is empty."}
    pieces = model.tokenizer.tokenize(cleaned)
    if all(piece == model.tokenizer.unk_token for piece in pieces):
        return {**result, "message": "The text has nothing the model recognizes."}
    values = model.predict_proba([text])[0]
    probabilities = {
        label: float(value) for label, value in zip(model.metadata["labels"], values)
    }
    return {
        **result,
        "label": max(probabilities, key=probabilities.get),
        "probabilities": probabilities,
    }
