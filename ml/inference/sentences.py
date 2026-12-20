"""Score each sentence with a calibrated model and show which words mattered.

A prediction describes the wording of one sentence in comparison with synthetic
training sentences. It is never added up to a result for a text or a person.
"""

from collections.abc import Callable
from typing import Literal, TypedDict

from ml.utils.calibration import apply_calibration


Label = Literal["distress_wording", "no_distress_wording", "uncertain", "not_recognized"]
# None means that the model knows nothing in the text.
PredictKnown = Callable[[list[str]], list[float | None]]

MAX_EXPLAINED_SENTENCES = 10
MAX_EXPLAINED_WORDS = 40
WORDS_SHOWN = 5
# Smaller changes are noise rather than an explanation.
MIN_CHANGE = 0.02


class WordEffect(TypedDict):
    word: str
    # Change in the probability of distress wording because the word is there.
    effect: float


class SentencePrediction(TypedDict):
    sentence: str
    label: Label
    probability: float | None
    words: list[WordEffect]
    explained: bool


def _label(probability: float | None, uncertain_below: float) -> Label:
    if probability is None:
        return "not_recognized"
    if max(probability, 1 - probability) < uncertain_below:
        return "uncertain"
    return "distress_wording" if probability >= 0.5 else "no_distress_wording"


def predict_sentences(
    sentences: list[str], predict: PredictKnown, calibration: dict
) -> list[SentencePrediction]:
    """Predict each sentence, then repeat without each word to see its effect."""

    def calibrated(texts: list[str]) -> list[float | None]:
        return [
            None if value is None else float(apply_calibration(calibration, value))
            for value in predict(texts)
        ]

    results: list[SentencePrediction] = [
        {
            "sentence": sentence,
            "label": _label(probability, calibration["uncertain_below"]),
            "probability": probability,
            "words": [],
            "explained": False,
        }
        for sentence, probability in zip(sentences, calibrated(sentences))
    ]
    # Sentences without distress wording have nothing to point at.
    chosen = [
        result for result in results
        if result["label"] in {"distress_wording", "uncertain"}
        and 1 < len(result["sentence"].split()) <= MAX_EXPLAINED_WORDS
    ][:MAX_EXPLAINED_SENTENCES]
    variants = [
        " ".join(words[:index] + words[index + 1 :])
        for result in chosen
        for words in [result["sentence"].split()]
        for index in range(len(words))
    ]
    without = iter(calibrated(variants))
    for result in chosen:
        effects = [
            {"word": word, "effect": result["probability"] - value}
            for word in result["sentence"].split()
            if (value := next(without)) is not None
        ]
        effects = [item for item in effects if abs(item["effect"]) >= MIN_CHANGE]
        effects.sort(key=lambda item: -abs(item["effect"]))
        result["words"] = effects[:WORDS_SHOWN]
        result["explained"] = True
    return results
