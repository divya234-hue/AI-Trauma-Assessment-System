"""Experimental signal measurements for fictional or synthetic audio only."""

from pathlib import Path
from typing import Literal, TypedDict

import librosa
import numpy as np

from ai_engine.nlp.text_preprocessing import tokenize_text
from ai_engine.speech.speech_to_text import _validate_synthetic_audio_path


SILENCE_TOP_DB = 60.0
PITCH_SEARCH_MIN_HZ = 50.0
PITCH_SEARCH_MAX_HZ = 1000.0
PITCH_HOP_LENGTH = 512


class AudioFeatureResult(TypedDict):
    status: Literal["features_extracted", "no_non_silent_audio"]
    sample_rate_hz: int
    duration_seconds: float
    non_silent_duration_seconds: float
    internal_pause_count: int
    internal_pause_durations_seconds: list[float]
    transcript_word_count: int | None
    words_per_minute: float | None
    pitch_median_hz: float | None
    pitch_25th_percentile_hz: float | None
    pitch_75th_percentile_hz: float | None
    silence_top_db: float
    pitch_search_range_hz: tuple[float, float]
    data_label: Literal["synthetic"]
    human_review_required: bool
    limitations: str


def extract_audio_features(
    audio_path: str | Path,
    reviewed_transcript: str | None = None,
) -> AudioFeatureResult:
    """Measure basic signal properties without inferring a mental-health state.

    The optional transcript should be operator-reviewed. Words per minute uses
    the full recording duration, including internal pauses.
    """
    path = _validate_synthetic_audio_path(audio_path)
    audio, sample_rate = librosa.load(path, sr=None, mono=True)
    return measure_signal(audio, sample_rate, reviewed_transcript)


def measure_signal(
    audio: np.ndarray,
    sample_rate: float,
    reviewed_transcript: str | None = None,
) -> AudioFeatureResult:
    """Measure already-decoded mono samples; see extract_audio_features."""
    if audio.size == 0:
        raise ValueError("audio file contains no decodable samples")

    duration_seconds = float(audio.size / sample_rate)
    active_intervals = (
        librosa.effects.split(audio, top_db=SILENCE_TOP_DB)
        if np.any(audio)
        else np.empty((0, 2), dtype=np.int64)
    )
    active_duration_seconds = sum(
        (int(end) - int(start)) / sample_rate
        for start, end in active_intervals
    )
    pause_durations = [
        (int(next_start) - int(end)) / sample_rate
        for (_, end), (next_start, _) in zip(
            active_intervals,
            active_intervals[1:],
        )
    ]

    if reviewed_transcript is None:
        transcript_word_count = None
        words_per_minute = None
    else:
        transcript_word_count = len(tokenize_text(reviewed_transcript))
        words_per_minute = (
            transcript_word_count / duration_seconds * 60
            if active_duration_seconds > 0
            else None
        )

    pitch_values = np.array([], dtype=np.float64)
    if active_intervals.size:
        pitch_track = librosa.yin(
            audio,
            fmin=PITCH_SEARCH_MIN_HZ,
            fmax=PITCH_SEARCH_MAX_HZ,
            sr=sample_rate,
            hop_length=PITCH_HOP_LENGTH,
        )
        pitch_times = librosa.times_like(
            pitch_track,
            sr=sample_rate,
            hop_length=PITCH_HOP_LENGTH,
        )
        active_frames = np.zeros(pitch_track.shape, dtype=bool)
        for start, end in active_intervals:
            active_frames |= (
                (pitch_times >= start / sample_rate)
                & (pitch_times < end / sample_rate)
            )
        pitch_values = pitch_track[active_frames]

    pitch_summary: tuple[float | None, float | None, float | None]
    if pitch_values.size:
        percentiles = np.percentile(pitch_values, [25, 50, 75])
        pitch_summary = (
            round(float(percentiles[1]), 2),
            round(float(percentiles[0]), 2),
            round(float(percentiles[2]), 2),
        )
    else:
        pitch_summary = (None, None, None)

    return {
        "status": (
            "features_extracted"
            if active_intervals.size
            else "no_non_silent_audio"
        ),
        "sample_rate_hz": int(sample_rate),
        "duration_seconds": round(duration_seconds, 3),
        "non_silent_duration_seconds": round(active_duration_seconds, 3),
        "internal_pause_count": len(pause_durations),
        "internal_pause_durations_seconds": [
            round(duration, 3) for duration in pause_durations
        ],
        "transcript_word_count": transcript_word_count,
        "words_per_minute": (
            round(words_per_minute, 2)
            if words_per_minute is not None
            else None
        ),
        "pitch_median_hz": pitch_summary[0],
        "pitch_25th_percentile_hz": pitch_summary[1],
        "pitch_75th_percentile_hz": pitch_summary[2],
        "silence_top_db": SILENCE_TOP_DB,
        "pitch_search_range_hz": (
            PITCH_SEARCH_MIN_HZ,
            PITCH_SEARCH_MAX_HZ,
        ),
        "data_label": "synthetic",
        "human_review_required": True,
        "limitations": (
            "Signal measurements are uncertain and are not speech or clinical "
            "judgments. Silence detection can include non-speech sounds; pitch "
            "depends on the configured search range. None of these values prove "
            "stress, trauma, truthfulness, or safety."
        ),
    }
