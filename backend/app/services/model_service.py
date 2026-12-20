"""Optional experimental text models, kept apart from the phrase rules.

Predictions are made on request and never stored, scored or used by a rule or a
review. The app works without any model: each one that cannot run says why.
"""

import json
import logging
import os
import subprocess
import threading
from functools import lru_cache
from queue import Empty, Queue

from ai_engine.assessment.explanation import split_sentences
from backend.app.config import PROJECT_ROOT, TEXT_MODELS, TRANSFORMER_PYTHON


logger = logging.getLogger(__name__)

BASELINE, TRANSFORMER = "baseline_v2", "transformer"
TITLES = {BASELINE: "TF-IDF + logistic regression", TRANSFORMER: "MuRIL"}
REGISTRY_PATH = PROJECT_ROOT / "ml" / "reports" / "registry.json"
CALIBRATION_PATH = PROJECT_ROOT / "ml" / "models" / "calibration-v1.json"
TRANSFORMER_WEIGHTS = (
    PROJECT_ROOT / "ml" / "models" / "transformer_v1" / "model.safetensors"
)
MAX_SENTENCES = 60
START_SECONDS, ANSWER_SECONDS = 120, 90


class ModelUnavailable(RuntimeError):
    """The message is shown to the user and never quotes submitted text."""


class TransformerWorker:
    """MuRIL in its own process, because PyTorch lives in another environment."""

    def __init__(self, command: list[str], start_seconds=START_SECONDS,
                 answer_seconds=ANSWER_SECONDS) -> None:
        self._command = command
        self._start_seconds, self._answer_seconds = start_seconds, answer_seconds
        self._lock = threading.Lock()
        self._process: subprocess.Popen | None = None
        self._answers: Queue[str | None] = Queue()
        self.sha256: str | None = None

    def _receive(self, seconds: float) -> dict:
        try:
            line = self._answers.get(timeout=seconds)
        except Empty:
            self._end()
            raise ModelUnavailable("MuRIL took too long and was stopped.") from None
        if line is None:
            self._end()
            raise ModelUnavailable("MuRIL stopped unexpectedly.")
        return json.loads(line)

    def _start(self) -> None:
        # The worker needs neither the encryption key nor any other app setting.
        environment = {
            name: value for name, value in os.environ.items()
            if not name.startswith("SAHAARA_")
        }
        self._answers = answers = Queue()
        try:
            process = subprocess.Popen(
                self._command,
                cwd=PROJECT_ROOT,
                env={**environment, "HF_HUB_OFFLINE": "1"},
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                # Error text could quote a sentence, so it is not kept.
                stderr=subprocess.DEVNULL,
                encoding="utf-8",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError:
            raise ModelUnavailable("MuRIL could not be started.") from None
        self._process = process

        def read() -> None:
            for line in process.stdout:
                answers.put(line)
            answers.put(None)

        threading.Thread(target=read, daemon=True).start()
        self.sha256 = self._receive(self._start_seconds).get("sha256")

    def _end(self) -> None:
        if self._process is not None:
            self._process.kill()
            self._process.wait()
            self._process.stdin.close()
            self._process = None

    def predict_known(self, texts: list[str]) -> list[float | None]:
        if not texts:
            return []
        with self._lock:
            if self._process is None or self._process.poll() is not None:
                self._end()
                self._start()
            try:
                self._process.stdin.write(json.dumps({"texts": texts}) + "\n")
                self._process.stdin.flush()
            except OSError:
                self._end()
                raise ModelUnavailable("MuRIL stopped unexpectedly.") from None
            return self._receive(self._answer_seconds)["probabilities"]

    def stop(self) -> None:
        with self._lock:
            self._end()


worker = TransformerWorker([str(TRANSFORMER_PYTHON), "-m", "ml.inference.worker"])


@lru_cache(maxsize=1)
def _baseline():
    try:
        from ml.inference.predictor import ModelError
        from ml.utils.models import load_baseline
    except ImportError:
        raise ModelUnavailable(
            "The packages in backend/requirements-models.txt are not installed."
        ) from None
    try:
        return load_baseline()
    except ModelError:
        raise ModelUnavailable("The model has not been trained on this computer.") from None


def unavailable_reason(name: str) -> str | None:
    """Why a model cannot run, without loading it. None if nothing is missing."""
    if name not in TEXT_MODELS:
        return "Switched off with SAHAARA_TEXT_MODELS."
    if not CALIBRATION_PATH.is_file():
        return "The calibration has not been fitted on this computer."
    if name == BASELINE:
        try:
            _baseline()
        except ModelUnavailable as error:
            return str(error)
        return None
    if not TRANSFORMER_WEIGHTS.is_file():
        return "The model has not been trained on this computer."
    if not TRANSFORMER_PYTHON.is_file():
        return "The separate .venv-ml environment is not installed."
    return None


def _run(name: str, sentences: list[str]) -> list[dict]:
    if reason := unavailable_reason(name):
        raise ModelUnavailable(reason)
    from ml.inference.sentences import predict_sentences

    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    settings = calibration["models"][name]
    if name == BASELINE:
        model = _baseline()
        predict, checksum = model.predict_known, lambda: model.metadata["sha256"]
    else:
        predict, checksum = worker.predict_known, lambda: worker.sha256
    results = predict_sentences(sentences, predict, settings)
    if checksum() != settings["model_sha256"]:
        raise ModelUnavailable("The calibration was fitted for another model.")
    return results


def _agreement(labels: list[str]) -> str | None:
    """How the models relate on one sentence. Needs at least two answers."""
    if len(labels) < 2:
        return None
    if {"uncertain", "not_recognized"} & set(labels):
        return "uncertain"
    return "agree" if len(set(labels)) == 1 else "disagree"


def predict(text: str) -> dict:
    """Ask every model about each sentence, one by one."""
    sentences = split_sentences(text)
    used = sentences[:MAX_SENTENCES]
    models = []
    for name, title in TITLES.items():
        entry = {"id": name, "title": title, "reason": None, "sentences": None}
        try:
            entry["sentences"] = _run(name, used)
        except ModelUnavailable as error:
            entry["reason"] = str(error)
        except Exception as error:  # An experiment must never break the app.
            logger.error("Text model %s failed: %s", name, type(error).__name__)
            entry["reason"] = "The model failed on this text."
        models.append(entry)
    answered = [m["sentences"] for m in models if m["sentences"] is not None]
    return {
        "models": models,
        "agreement": [
            _agreement([sentences[i]["label"] for sentences in answered])
            for i in range(len(used))
        ],
        "sentences_not_checked": len(sentences) - len(used),
        "source": "trained_model",
        "experimental": True,
    }


def overview() -> dict:
    """Saved evaluation figures, and which models can run here."""
    try:
        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        registry = None
    return {
        "registry": registry,
        "available": [
            {"id": name, "title": title, "reason": unavailable_reason(name)}
            for name, title in TITLES.items()
        ],
    }
