"""Local Whisper transcription for fictional or synthetic audio only."""

from functools import lru_cache
from pathlib import Path
from typing import Literal, TypedDict

import numpy as np
from faster_whisper import WhisperModel


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC_AUDIO_DIR = (PROJECT_ROOT / "data" / "synthetic").resolve()
MODEL_CACHE_DIR = PROJECT_ROOT / "ai_engine" / "models"
MODEL_SIZE = "small"
SUPPORTED_LANGUAGES = {"en", "hi"}
SUPPORTED_AUDIO_SUFFIXES = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm"}


class TranscriptSegment(TypedDict):
    start: float
    end: float
    text: str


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


@lru_cache(maxsize=1)
def _load_model() -> WhisperModel:
    """Load the CPU model once; weights download on the first transcription."""
    return WhisperModel(
        MODEL_SIZE,
        device="cpu",
        compute_type="int8",
        download_root=str(MODEL_CACHE_DIR),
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
    return any(MODEL_CACHE_DIR.glob(f"*whisper-{MODEL_SIZE}/snapshots/*/model.bin"))


def transcribe_audio(
    audio_path: str | Path,
    language: str | None = None,
) -> TranscriptionResult:
    """Transcribe synthetic audio locally and return review-required output.

    Set language to "en" or "hi" to specify a language, or leave it as None
    for automatic detection. Hinglish transcription is not guaranteed.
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
            raise ValueError("language must be 'en', 'hi', or None for auto-detection")

    segments, info = _load_model().transcribe(
        source,
        language=language,
        task="transcribe",
    )
    segment_results: list[TranscriptSegment] = [
        {
            "start": segment.start,
            "end": segment.end,
            "text": segment.text.strip(),
        }
        for segment in segments
    ]
    transcript = " ".join(
        segment["text"] for segment in segment_results if segment["text"]
    )

    return {
        "status": "completed" if transcript else "no_speech_detected",
        "text": transcript,
        "language": info.language,
        "language_probability": info.language_probability,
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
