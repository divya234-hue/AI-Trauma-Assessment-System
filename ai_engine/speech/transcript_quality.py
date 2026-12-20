"""Warn when a recording or its machine transcript deserves extra doubt.

These checks describe the recording and the speech model's own figures. They
are not transcription accuracy, and they say nothing about the speaker.
"""

from typing import Literal, TypedDict

import numpy as np


QualityLevel = Literal["no_warnings", "check_carefully", "unreliable"]

# Whisper's own limits for retrying a passage.
LOW_LOG_PROBABILITY = -1.0
HIGH_COMPRESSION_RATIO = 2.4
HIGH_NO_SPEECH_PROBABILITY = 0.6
# Chosen for this project by listening and by the noise test in the test suite.
LOW_LANGUAGE_PROBABILITY = 0.7
LOW_LEVEL_CONTRAST_DB = 12.0
QUIET_LEVEL_DBFS = -45.0
CLIPPED_SHARE = 0.001
SHORT_SECONDS = 1.0

_FRAME_SECONDS = 0.03
_SILENCE_DBFS = -100.0


class QualityWarning(TypedDict):
    code: str
    message: str


class QualityMeasurements(TypedDict):
    speech_level_dbfs: float
    level_contrast_db: float
    clipped_percent: float


class TranscriptQuality(TypedDict):
    level: QualityLevel
    warnings: list[QualityWarning]
    measurements: QualityMeasurements
    explanation: str


_MESSAGES = {
    "no_speech": "No speech was recognized.",
    "invented_words": (
        "Some passages may not be speech at all. Whisper can invent words for "
        "noise or silence."
    ),
    "repetition": (
        "Some passages repeat themselves in a way that often means the model got "
        "stuck."
    ),
    "unsure_words": "The model was unsure about the words in some passages.",
    "unsure_language": (
        "The spoken language was uncertain. Choose the language yourself and "
        "transcribe again."
    ),
    "wrong_script": (
        "Hindi was chosen, but the transcript has no Devanagari. Check the "
        "chosen language."
    ),
    "noisy": (
        "Speech is hardly louder than the background, for example because of "
        "noise or music."
    ),
    "quiet": "The recording is very quiet.",
    "clipped": "The recording is distorted because it was too loud.",
    "short": "The recording is very short, so there is little context.",
}
_UNRELIABLE = {"no_speech", "invented_words", "repetition"}


def is_uncertain_segment(segment: dict) -> bool:
    """True when the model's own figures ask for a second listen."""
    return (
        segment["average_log_probability"] < LOW_LOG_PROBABILITY
        or segment["compression_ratio"] > HIGH_COMPRESSION_RATIO
        or segment["no_speech_probability"] > HIGH_NO_SPEECH_PROBABILITY
    )


def measure_recording(samples: np.ndarray, sample_rate: int) -> QualityMeasurements:
    """Compare loud and quiet moments. `level_contrast_db` is not a true SNR."""
    size = max(1, int(sample_rate * _FRAME_SECONDS))
    count = samples.size // size
    frames = samples[: count * size].reshape(count, size) if count else samples[None, :]
    power = np.mean(np.square(frames, dtype=np.float64), axis=1)
    levels = 10 * np.log10(np.maximum(power, 10 ** (_SILENCE_DBFS / 10)))
    quiet, loud = np.percentile(levels, [10, 95])
    return {
        "speech_level_dbfs": round(float(loud), 1),
        "level_contrast_db": round(float(loud - quiet), 1),
        "clipped_percent": round(float(np.mean(np.abs(samples) >= 0.999)) * 100, 3),
    }


def _has_devanagari(text: str) -> bool:
    return any("\u0900" <= character <= "\u097f" for character in text)


def assess_transcript(
    transcript: dict,
    samples: np.ndarray,
    sample_rate: int,
    requested_language: str | None,
) -> TranscriptQuality:
    """Collect reasons to doubt a transcript made from these samples."""
    if samples.size == 0:
        raise ValueError("samples must not be empty")
    measured = measure_recording(samples, sample_rate)
    segments = transcript["segments"]
    codes: list[str] = []

    if not transcript["text"]:
        codes.append("no_speech")
    if any(
        segment["no_speech_probability"] > HIGH_NO_SPEECH_PROBABILITY
        and segment["average_log_probability"] < LOW_LOG_PROBABILITY
        for segment in segments
    ):
        codes.append("invented_words")
    if any(s["compression_ratio"] > HIGH_COMPRESSION_RATIO for s in segments):
        codes.append("repetition")
    if any(s["average_log_probability"] < LOW_LOG_PROBABILITY for s in segments):
        codes.append("unsure_words")
    if (
        requested_language is None
        and transcript["language_probability"] < LOW_LANGUAGE_PROBABILITY
    ):
        codes.append("unsure_language")
    if (
        requested_language == "hi"
        and transcript["text"]
        and not _has_devanagari(transcript["text"])
    ):
        codes.append("wrong_script")
    if measured["speech_level_dbfs"] < QUIET_LEVEL_DBFS:
        codes.append("quiet")
    elif measured["level_contrast_db"] < LOW_LEVEL_CONTRAST_DB:
        codes.append("noisy")
    if measured["clipped_percent"] > CLIPPED_SHARE * 100:
        codes.append("clipped")
    if samples.size / sample_rate < SHORT_SECONDS:
        codes.append("short")

    level: QualityLevel = "no_warnings"
    if codes:
        level = "unreliable" if _UNRELIABLE & set(codes) else "check_carefully"
    return {
        "level": level,
        "warnings": [{"code": code, "message": _MESSAGES[code]} for code in codes],
        "measurements": measured,
        "explanation": (
            "These checks find some common problems. No warning does not mean the "
            "transcript is correct, and nothing here describes the speaker."
        ),
    }
