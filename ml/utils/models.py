"""One way to ask either trained model for the probability of distress wording."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from ml.inference.predictor import load_model
from ml.training.train_baseline_v2 import model_path
from ml.utils.preprocessing import clean_text


BASELINE, TRANSFORMER = "baseline_v2", "transformer"
TITLES = {BASELINE: "TF-IDF + logistic regression", TRANSFORMER: "MuRIL"}


@dataclass(frozen=True)
class TextModel:
    # Raw probability of distress wording, one per text.
    predict: Callable[[list[str]], np.ndarray]
    # Whether the model knows any part of the text.
    recognizes: Callable[[str], bool]
    metadata: dict

    def predict_known(self, texts: list[str]) -> list[float | None]:
        """Like `predict`, but None where the score would be a guess."""
        if not texts:
            return []
        return [
            float(value) if clean_text(text) and self.recognizes(text) else None
            for text, value in zip(texts, self.predict(texts))
        ]


def load_baseline() -> TextModel:
    model = load_model(model_path())
    column = list(model.pipeline.classes_).index(model.metadata["positive_label"])
    return TextModel(
        lambda texts: model.pipeline.predict_proba(texts)[:, column],
        lambda text: model.pipeline[:-1].transform([text]).nnz > 0,
        model.metadata,
    )


def load_transformer(device: str | None = None) -> TextModel:
    """Needs the .venv-ml environment."""
    from ml.inference.transformer_predictor import load_transformer as load

    model = load(device=device)
    column = model.metadata["labels"].index(model.metadata["positive_label"])
    unknown = model.tokenizer.unk_token
    return TextModel(
        lambda texts: model.predict_proba(texts)[:, column],
        lambda text: any(
            piece != unknown for piece in model.tokenizer.tokenize(clean_text(text))
        ),
        model.metadata,
    )


LOADERS = {BASELINE: load_baseline, TRANSFORMER: load_transformer}
