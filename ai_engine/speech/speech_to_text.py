"""Local Whisper transcription for fictional or synthetic audio only."""

import ctypes
import logging
import os
import sys
import sysconfig
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Literal, TypedDict

import ctranslate2
import numpy as np
from faster_whisper import WhisperModel


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC_AUDIO_DIR = (PROJECT_ROOT / "data" / "synthetic").resolve()
MODEL_CACHE_DIR = PROJECT_ROOT / "ai_engine" / "models"
# Exact published versions, so a changed upload is never picked up silently.
MODELS = {
    "small": (
        "Systran/faster-whisper-small",
        "536b0662742c02347bc0e980a01041f333bce120",
    ),
    "medium": (
        "Systran/faster-whisper-medium",
        "08e178d48790749d25932bbc082711ddcfdfbc4f",
    ),
    "large-v3-turbo": (
        "mobiuslabsgmbh/faster-whisper-large-v3-turbo",
        "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf",
    ),
}
MODEL_DOWNLOAD_MB = {"small": 480, "medium": 1500, "large-v3-turbo": 1600}
MODEL_SIZE = os.environ.get("SAHAARA_SPEECH_MODEL", "").strip() or "large-v3-turbo"
if MODEL_SIZE not in MODELS:
    raise ValueError(f"SAHAARA_SPEECH_MODEL must be one of: {', '.join(MODELS)}")

SUPPORTED_LANGUAGES = {"en", "hi", "hinglish"}
# Whisper has no Hinglish setting. Seeing both scripts in the text "before" the
# recording makes it keep English words in Latin letters. None of these English
# words occur in the evaluation sentences, so the hint cannot inflate scores.
HINGLISH_PROMPT = (
    "नमस्ते, मैं market से call कर रहा हूँ। मेरा bus ticket और bank का form खो गया है।"
)
SUPPORTED_AUDIO_SUFFIXES = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm"}


class TranscriptSegment(TypedDict):
    start: float
    end: float
    text: str
    # The model's own figures. They are not accuracy; see transcript_quality.py.
    average_log_probability: float
    no_speech_probability: float
    compression_ratio: float


class TranscriptionResult(TypedDict):
    status: Literal["completed", "no_speech_detected"]
    text: str
    language: str
    language_probability: float
    segments: list[TranscriptSegment]
    model_size: str
    data_label: Literal["synthetic"]
    human_review_required: bool
    operator_correction_required: bool
    notice: str


logger = logging.getLogger(__name__)
# One recording at a time: parallel runs could exhaust memory.
_transcription_lock = Lock()


@lru_cache(maxsize=1)
def speech_device() -> Literal["CPU", "GPU"]:
    """Use an NVIDIA GPU only when its driver and libraries are all usable."""
    if not ctranslate2.get_cuda_device_count():
        return "CPU"
    if sys.platform == "win32":
        # Installed by backend/requirements-gpu.txt; Windows needs the path.
        packages = Path(sysconfig.get_path("purelib")) / "nvidia"
        for folder in packages.glob("*/bin"):
            os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ['PATH']}"
        names = ("cublas64_12.dll", "cudnn64_9.dll")
    else:
        names = ("libcublas.so.12", "libcudnn.so.9")
    try:
        for name in names:
            # winmode=0 makes Windows search PATH, which Python skips by default.
            ctypes.CDLL(name, winmode=0)
    except OSError:
        logger.info("%s is not installed, so speech runs on the CPU", name)
        return "CPU"
    return "GPU"


@lru_cache(maxsize=1)
def _load_model() -> WhisperModel:
    """Load the model once; weights download on the first transcription."""
    repository, revision = MODELS[MODEL_SIZE]
    on_gpu = speech_device() == "GPU"
    return WhisperModel(
        repository,
        device="cuda" if on_gpu else "cpu",
        compute_type="int8_float16" if on_gpu else "int8",
        download_root=str(MODEL_CACHE_DIR),
        revision=revision,
    )


def _validate_synthetic_audio_path(audio_path: str | Path) -> Path:
    """Allow existing, non-empty audio files only inside data/synthetic."""
    path = Path(audio_path).expanduser().resolve(strict=True)
    if not path.is_relative_to(SYNTHETIC_AUDIO_DIR):
        raise ValueError("Only audio files under data/synthetic may be processed")
    if not path.is_file():
        raise ValueError("audio_path must point to a file")
    if path.suffix.casefold() not in SUPPORTED_AUDIO_SUFFIXES:
        supported = ", ".join(sorted(SUPPORTED_AUDIO_SUFFIXES))
        raise ValueError(f"unsupported audio format; use one of: {supported}")
    if path.stat().st_size == 0:
        raise ValueError("audio file must not be empty")
    return path


def is_model_downloaded() -> bool:
    """Report whether the speech model is already cached, without loading it."""
    repository, revision = MODELS[MODEL_SIZE]
    folder = f"models--{repository.replace('/', '--')}"
    return (MODEL_CACHE_DIR / folder / "snapshots" / revision / "model.bin").is_file()


def transcribe_audio(
    audio_path: str | Path,
    language: str | None = None,
) -> TranscriptionResult:
    """Transcribe synthetic audio locally and return review-required output.

    Set language to "en", "hi" or "hinglish", or leave it as None for automatic
    detection, which never reports Hinglish.
    """
    path = _validate_synthetic_audio_path(audio_path)
    return _transcribe(str(path), language)


def transcribe_samples(
    samples: np.ndarray,
    language: str | None = None,
) -> TranscriptionResult:
    """Transcribe already-decoded 16 kHz mono synthetic audio."""
    return _transcribe(samples, language)


def _transcribe(
    source: str | np.ndarray,
    language: str | None,
) -> TranscriptionResult:
    if language is not None:
        language = language.strip().lower()
        if language not in SUPPORTED_LANGUAGES:
            raise ValueError("language must be 'en', 'hi', 'hinglish', or None for auto-detection")

    hint = {"initial_prompt": HINGLISH_PROMPT} if language == "hinglish" else {}
    spoken = "hi" if language == "hinglish" else language

    def run(spoken_language: str | None):
        return _load_model().transcribe(
            source,
            language=spoken_language,
            task="transcribe",
            # Skip silent parts, where Whisper can invent words.
            vad_filter=True,
            **hint,
        )

    with _transcription_lock:
        segments, info = run(spoken)
        detected, probability = info.language, info.language_probability
        if spoken is None and detected == "ur":
            # Spoken Urdu and Hindi are alike, and Urdu is not supported here.
            segments, _ = run("hi")
            detected = "hi"
        # The model runs while the segments are read.
        segment_results: list[TranscriptSegment] = [
            {
                "start": segment.start,
                "end": segment.end,
                "text": segment.text.strip(),
                "average_log_probability": round(segment.avg_logprob, 3),
                "no_speech_probability": round(segment.no_speech_prob, 3),
                "compression_ratio": round(segment.compression_ratio, 3),
            }
            for segment in segments
        ]
    transcript = " ".join(
        segment["text"] for segment in segment_results if segment["text"]
    )

    return {
        "status": "completed" if transcript else "no_speech_detected",
        "text": transcript,
        "language": "hinglish" if language == "hinglish" else detected,
        "language_probability": probability,
        "segments": segment_results,
        "model_size": MODEL_SIZE,
        "data_label": "synthetic",
        "human_review_required": True,
        "operator_correction_required": True,
        "notice": (
            "Machine transcription may be incorrect and must be reviewed and "
            "corrected by an operator. Language probability is not transcription "
            "accuracy. Audio and transcription do not diagnose or prove a condition."
        ),
    }
