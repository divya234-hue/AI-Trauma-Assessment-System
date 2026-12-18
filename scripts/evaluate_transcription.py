"""Measure Hindi and Hinglish error rates on synthetic speech.

1. Make the recordings (needs `pip install piper-tts` and Piper's Hindi voices,
   for example `python -m piper.download_voices hi_IN-rohan-medium`):
     python scripts/evaluate_transcription.py --voices <folder with .onnx files>
2. Transcribe them with the app's own pipeline and print the error rates:
     python scripts/evaluate_transcription.py

Set SAHAARA_SPEECH_MODEL to compare models. Recordings go to
data/processed/speech_evaluation, which Git ignores.
"""

import argparse
import json
import sys
import time
import wave
from collections import defaultdict
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.speech.audio_decoding import decode_audio  # noqa: E402
from ai_engine.speech.error_rates import count_errors  # noqa: E402
from ai_engine.speech.speech_to_text import (  # noqa: E402
    MODEL_SIZE,
    speech_device,
    transcribe_samples,
)


DATASET = PROJECT_ROOT / "data" / "synthetic" / "speech_evaluation_cases.json"
RECORDINGS = PROJECT_ROOT / "data" / "processed" / "speech_evaluation"
LANGUAGE_CODES = {"hindi": "hi", "hinglish": "hinglish"}
NOISE_RATIO_DB = 10


def _write_wave(path: Path, samples: np.ndarray, sample_rate: int) -> None:
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(sample_rate)
        file.writeframes(np.clip(samples, -32768, 32767).astype("<i2").tobytes())


def generate(dataset: dict, voices: Path) -> None:
    """Speak every sentence with every voice, with and without noise."""
    from piper import PiperVoice

    models = sorted(voices.glob("*.onnx"))
    if not models:
        raise SystemExit(f"No Piper voices (.onnx) found in {voices}")
    RECORDINGS.mkdir(parents=True, exist_ok=True)
    random = np.random.default_rng(0)
    for model in models:
        voice = PiperVoice.load(str(model))
        for case in dataset["cases"]:
            # A Hindi voice cannot read Latin letters, so use Hindi spellings.
            spoken = " ".join(
                dataset["english_words"].get(word, word)
                for word in case["reference"].split()
            )
            chunks = list(voice.synthesize(spoken))
            samples = np.concatenate([chunk.audio_int16_array for chunk in chunks])
            samples = samples.astype(np.float64)
            noise = random.standard_normal(samples.size)
            noise *= np.sqrt(np.mean(samples**2) / 10 ** (NOISE_RATIO_DB / 10))
            rate = chunks[0].sample_rate
            stem = f"{case['id']}_{model.stem}"
            _write_wave(RECORDINGS / f"{stem}_clean.wav", samples, rate)
            _write_wave(RECORDINGS / f"{stem}_noisy.wav", samples + noise, rate)


def evaluate(dataset: dict, automatic: bool, show: bool) -> None:
    totals: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0] * 4)
    available = len(list(RECORDINGS.glob("*.wav")))
    count, started = 0, time.perf_counter()
    for case in dataset["cases"]:
        for path in sorted(RECORDINGS.glob(f"{case['id']}_*.wav")):
            language = None if automatic else LANGUAGE_CODES[case["language"]]
            result = transcribe_samples(decode_audio(path.read_bytes()), language)
            errors = count_errors(
                case["reference"], result["text"], dataset["english_words"]
            )
            condition = path.stem.rsplit("_", 1)[1]
            key = (case["language"], condition)
            totals[key] = [old + new for old, new in zip(totals[key], errors)]
            count += 1
            if count % 10 == 0:
                print(f"{count} of {available} done on the {speech_device()}",
                      file=sys.stderr, flush=True)
            if show and errors[0]:
                print(f"{path.stem}\n  said  {case['reference']}\n  heard {result['text']}")
    if not count:
        raise SystemExit(f"No recordings in {RECORDINGS}. Create them with --voices.")

    print(f"Model {MODEL_SIZE} on the {speech_device()}, {count} recordings, "
          f"{(time.perf_counter() - started) / count:.1f} s each")
    print("| Language | Sound | Words | WER | CER |\n|---|---|---|---|---|")
    for (language, condition), (errors, words, slips, letters) in sorted(totals.items()):
        print(f"| {language.title()} | {condition} | {words} | "
              f"{errors / words:.1%} | {slips / letters:.1%} |")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--voices", type=Path, help="create recordings with these voices")
    parser.add_argument("--auto", action="store_true", help="let the model detect the language")
    parser.add_argument("--show", action="store_true", help="print each transcript with errors")
    arguments = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    if arguments.voices:
        generate(dataset, arguments.voices)
    else:
        evaluate(dataset, arguments.auto, arguments.show)


if __name__ == "__main__":
    main()
