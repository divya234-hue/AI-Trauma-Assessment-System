"""Fine-tune a small multilingual transformer on dataset version 2.

    .venv-ml/Scripts/python.exe -m ml.training.train_transformer

Fits on version 2 train. Version 2 validation decides when to stop and which
candidate wins. No test set is read. Needs the separate environment described in
docs/ml-transformer-experiment.md.
"""

import gc
import hashlib
import json
import platform
import random
import time
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

import ml.utils.transformer_setup  # noqa: F401  (must come before torch)
import numpy as np
import torch
import transformers
from sklearn.metrics import accuracy_score, f1_score
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    get_linear_schedule_with_warmup,
)

from ml.training.prepare_data_v2 import SPLITS_DIR
from ml.training.train_baseline import MODELS_DIR
from ml.utils.dataset_loader import PROJECT_ROOT, Row, load_config
from ml.utils.preprocessing import clean_texts
from ml.utils.splitting import load_manifest, load_split


MODEL_DIR = MODELS_DIR / "transformer_v1"
REPORT_PATH = PROJECT_ROOT / "ml" / "reports" / "transformer_v1" / "training.json"
transformers.utils.logging.disable_progress_bar()

METADATA_FILE = "experiment.json"
WEIGHTS_FILE = "model.safetensors"


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.benchmark = False
    torch.use_deterministic_algorithms(True)


def tokenize(tokenizer, texts: list[str], max_length: int) -> dict[str, torch.Tensor]:
    """Clean the texts as the baseline does and pad them to the longest one."""
    return dict(tokenizer(
        clean_texts(texts), truncation=True, max_length=max_length,
        padding=True, return_tensors="pt",
    ))


def batches(count: int, size: int, seed: int | None = None) -> Iterator[list[int]]:
    """Yield row numbers, shuffled if a seed is given."""
    order = list(range(count))
    if seed is not None:
        random.Random(seed).shuffle(order)
    for start in range(0, count, size):
        yield order[start:start + size]


@torch.inference_mode()
def predict_probabilities(
    model, tokenizer, texts: list[str], max_length: int, batch_size: int = 32
) -> np.ndarray:
    """Return one row per text and one column per label, in full precision."""
    model.eval()
    parts = []
    for rows in batches(len(texts), batch_size):
        inputs = tokenize(tokenizer, [texts[row] for row in rows], max_length)
        logits = model(**{k: v.to(model.device) for k, v in inputs.items()}).logits
        parts.append(torch.softmax(logits.double(), dim=-1).cpu().numpy())
    return np.concatenate(parts)


def validate(model, tokenizer, rows: list[Row], labels: list[str], settings: dict):
    values = predict_probabilities(
        model, tokenizer, [row["text"] for row in rows], settings["max_length"]
    )
    truth = [labels.index(row["label"]) for row in rows]
    predicted = values.argmax(axis=1)
    return {
        "validation_accuracy": float(accuracy_score(truth, predicted)),
        "validation_macro_f1": float(f1_score(truth, predicted, average="macro")),
        "validation_loss": float(-np.log(values[range(len(truth)), truth]).mean()),
    }


def fit(
    model,
    tokenizer,
    train_rows: list[Row],
    validation_rows: list[Row],
    labels: list[str],
    settings: dict,
    learning_rate: float,
    seed: int,
    checkpoint: Path,
) -> dict:
    """Train `model`, keeping the epoch with the best validation macro F1.

    Each better epoch overwrites the checkpoint, so it holds the best weights
    when training ends. The first of equal epochs wins.
    """
    size, steps = settings["batch_size"], settings["gradient_accumulation_steps"]
    updates = -(-len(train_rows) // (size * steps)) * settings["max_epochs"]
    plain = [
        parameter for name, parameter in model.named_parameters()
        if name.endswith("bias") or "layernorm" in name.lower().replace("_", "")
    ]
    skipped = {id(p) for p in plain}
    optimizer = torch.optim.AdamW(
        [
            {"params": [p for p in model.parameters() if id(p) not in skipped],
             "weight_decay": settings["weight_decay"]},
            {"params": plain, "weight_decay": 0.0},
        ],
        lr=learning_rate,
    )
    schedule = get_linear_schedule_with_warmup(
        optimizer, round(updates * settings["warmup_share"]), updates
    )
    mixed = settings["mixed_precision"] and model.device.type == "cuda"
    history, best, waited = [], None, 0
    started = time.perf_counter()

    for epoch in range(1, settings["max_epochs"] + 1):
        model.train()
        total_loss = 0.0
        # A group is the set of batches behind one weight update.
        for group in batches(len(train_rows), size * steps, seed * 1000 + epoch):
            for start in range(0, len(group), size):
                rows = [train_rows[index] for index in group[start:start + size]]
                inputs = tokenize(
                    tokenizer, [row["text"] for row in rows], settings["max_length"]
                )
                inputs["labels"] = torch.tensor(
                    [labels.index(row["label"]) for row in rows]
                )
                with torch.autocast(
                    model.device.type, dtype=torch.bfloat16, enabled=mixed
                ):
                    loss = model(
                        **{k: v.to(model.device) for k, v in inputs.items()}
                    ).loss
                # Weighted by rows, so a short last batch does not count double.
                (loss * len(rows) / len(group)).backward()
                total_loss += loss.item() * len(rows)
            torch.nn.utils.clip_grad_norm_(
                model.parameters(), settings["max_gradient_norm"]
            )
            optimizer.step()
            schedule.step()
            optimizer.zero_grad(set_to_none=True)

        result = {
            "epoch": epoch, "train_loss": total_loss / len(train_rows),
            **validate(model, tokenizer, validation_rows, labels, settings),
        }
        history.append(result)
        if best is None or result["validation_macro_f1"] > best["validation_macro_f1"]:
            best, waited = result, 0
            model.save_pretrained(checkpoint)
            tokenizer.save_pretrained(checkpoint)
        else:
            waited += 1
            if waited >= settings["early_stopping_patience"]:
                break
    return {
        "best": best,
        "epochs_run": len(history),
        "stopped_early": len(history) < settings["max_epochs"],
        "seconds": time.perf_counter() - started,
        "history": history,
    }


def save_metadata(checkpoint: Path, metadata: dict) -> None:
    """Describe a checkpoint, including a checksum of its weights."""
    with (checkpoint / WEIGHTS_FILE).open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    (checkpoint / METADATA_FILE).write_text(
        json.dumps({**metadata, "sha256": digest}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n",
    )


def load_pretrained(candidate: dict, labels: list[str], device: str):
    """Download if needed, and add an untrained classification head."""
    options = {"revision": candidate["revision"]}
    tokenizer = AutoTokenizer.from_pretrained(candidate["name"], **options)
    model = AutoModelForSequenceClassification.from_pretrained(
        candidate["name"], **options,
        num_labels=len(labels),
        id2label=dict(enumerate(labels)),
        label2id={label: number for number, label in enumerate(labels)},
        # The plain version of attention gives repeatable gradients.
        attn_implementation="eager",
        dtype=torch.float32,
    )
    return model.to(device), tokenizer


def run(candidate, learning_rate, seed, config, data, rows, device, checkpoint) -> dict:
    """Train one candidate once and return its results."""
    set_seed(seed)  # Before loading, because the new head starts at random values.
    model, tokenizer = load_pretrained(candidate, data["labels"], device)
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    result = fit(
        model, tokenizer, rows["train"], rows["validation"], data["labels"],
        config["training"], learning_rate, seed, checkpoint,
    )
    result = {
        "base_model": candidate["name"], "revision": candidate["revision"],
        "learning_rate": learning_rate, "seed": seed,
        "parameters": sum(p.numel() for p in model.parameters()),
        "peak_gpu_mb": (
            torch.cuda.max_memory_allocated() / 2**20 if device == "cuda" else None
        ),
        **result,
    }
    del model
    gc.collect()
    torch.cuda.empty_cache()
    best = result["best"]
    print(
        f"  {candidate['name']:<46} lr {learning_rate:g}  seed {seed}  "
        f"best epoch {best['epoch']:>2} of {result['epochs_run']:>2}  "
        f"macro F1 {best['validation_macro_f1']:.4f}  {result['seconds']:.0f} s",
        flush=True,
    )
    return result


def main() -> None:
    config, data = load_config("transformer"), load_config("data_v2")
    manifest = load_manifest(SPLITS_DIR)
    rows = {name: load_split(name, SPLITS_DIR) for name in ("train", "validation")}
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"{manifest['dataset_version']} on {device}. {manifest['note']}")

    attempt = MODELS_DIR / "transformer_attempt"  # Holds the latest attempt.
    runs, best = [], None
    for candidate in config["candidates"]:
        for learning_rate in config["learning_rates"]:
            result = run(
                candidate, learning_rate, config["seed"], config, data, rows, device,
                attempt,
            )
            runs.append(result)
            score = result["best"]["validation_macro_f1"]
            if best is None or score > best["best"]["validation_macro_f1"]:
                best = result
                MODEL_DIR.mkdir(parents=True, exist_ok=True)
                for path in attempt.iterdir():
                    path.replace(MODEL_DIR / path.name)

    candidate = {"name": best["base_model"], "revision": best["revision"]}
    repeats = [
        run(candidate, best["learning_rate"], seed, config, data, rows, device, attempt)
        for seed in config["extra_seeds"]
    ]
    for path in attempt.iterdir():
        path.unlink()
    attempt.rmdir()

    details = {
        "model_name": f"transformer-v1-{candidate['name'].split('/')[-1]}",
        "description": config["description"],
        "base_model": candidate["name"],
        "base_revision": candidate["revision"],
        "dataset_version": manifest["dataset_version"],
        "dataset_fingerprint": manifest["dataset_fingerprint"],
        "synthetic_data": manifest["synthetic"],
        "note": manifest["note"],
        "labels": data["labels"],
        "positive_label": data["positive_label"],
        "seed": config["seed"],
        "max_length": config["training"]["max_length"],
        "training_config": config,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "versions": {
            "python": platform.python_version(), "torch": torch.__version__,
            "transformers": transformers.__version__,
        },
        "device": torch.cuda.get_device_name(0) if device == "cuda" else "cpu",
        "results": best,
    }
    save_metadata(MODEL_DIR, details)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps({**details, "all_runs": runs, "other_seeds": repeats}, indent=2)
        + "\n",
        encoding="utf-8", newline="\n",
    )
    print(f"Chosen: {details['model_name']}, learning rate {best['learning_rate']:g}")
    print(f"Saved: {MODEL_DIR.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
