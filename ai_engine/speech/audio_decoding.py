"""Bounded, in-memory decoding of uploaded synthetic audio."""

import io

import av
import numpy as np


TARGET_SAMPLE_RATE = 16_000
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_DURATION_SECONDS = 120


class AudioValidationError(ValueError):
    """The upload is not an accepted audio file; the message is user-safe."""


def _identify_container(data: bytes) -> str | None:
    """Map leading bytes to one explicit FFmpeg demuxer.

    Naming the demuxer stops FFmpeg from guessing playlist formats that can
    open other files or URLs.
    """
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if data[:4] == b"fLaC":
        return "flac"
    if data[:4] == b"OggS":
        return "ogg"
    if data[:4] == b"\x1aE\xdf\xa3":
        return "matroska"
    if data[4:8] == b"ftyp":
        return "mp4"
    if data[:3] == b"ID3" or (
        len(data) > 1 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0
    ):
        return "mp3"
    return None


def decode_audio(data: bytes) -> np.ndarray:
    """Return 16 kHz mono float32 samples, or raise AudioValidationError."""
    if not data:
        raise AudioValidationError("The audio file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise AudioValidationError("The audio file is larger than 10 MB.")
    container_format = _identify_container(data)
    if container_format is None:
        raise AudioValidationError(
            "The file content is not WAV, MP3, M4A, FLAC, OGG or WebM audio."
        )

    chunks: list[np.ndarray] = []
    sample_count = 0
    try:
        with av.open(io.BytesIO(data), format=container_format) as container:
            if not container.streams.audio:
                raise AudioValidationError("The file has no audio track.")
            resampler = av.AudioResampler(
                format="s16", layout="mono", rate=TARGET_SAMPLE_RATE
            )
            for frame in container.decode(audio=0):
                for resampled in resampler.resample(frame):
                    chunk = resampled.to_ndarray().reshape(-1)
                    chunks.append(chunk)
                    sample_count += chunk.size
                if sample_count > MAX_DURATION_SECONDS * TARGET_SAMPLE_RATE:
                    raise AudioValidationError(
                        f"The audio is longer than {MAX_DURATION_SECONDS} seconds."
                    )
            for resampled in resampler.resample(None):
                chunks.append(resampled.to_ndarray().reshape(-1))
    except av.error.FFmpegError as error:
        raise AudioValidationError("The audio file could not be decoded.") from error

    if not chunks or not sample_count:
        raise AudioValidationError("The audio file contains no sound data.")
    return np.concatenate(chunks).astype(np.float32) / 32768.0
