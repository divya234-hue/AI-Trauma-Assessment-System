"""Compare the transformer with the version 2 baseline on identical rows.

    .venv-ml/Scripts/python.exe -m ml.evaluation.evaluate_transformer

Both models are only read. All data is synthetic, so nothing here describes real
use. Speed and memory are measured on this computer and go to benchmark.json.
"""

import csv
import gc
import json
import platform
import time
from pathlib import Path
from statistics import median

import ml.utils.transformer_setup  # noqa: F401  (must come before torch)
import numpy as np
import torch
from sklearn.metrics import classification_report, confusion_matrix

from ml.evaluation.analyze_errors import (
    FALSE_NEGATIVE,
    FALSE_POSITIVE,
    SYNTHETIC,
    _table,
    categorize,
    measure,
)
from ml.evaluation.evaluate_baseline_v2 import compare, metrics, pairs_solved, subgroups
from ml.inference.predictor import load_model
from ml.inference.transformer_predictor import load_transformer
from ml.training.prepare_data_v2 import SPLITS_DIR
from ml.training.prepare_test_v2 import TEST_DIR as TEST_V2_DIR
from ml.training.prepare_test_v3 import TEST_DIR as TEST_V3_DIR
from ml.training.train_baseline_v2 import model_path
from ml.training.train_transformer import MODEL_DIR
from ml.utils.dataset_loader import PROJECT_ROOT, DatasetError, Row
from ml.utils.splitting import load_manifest, load_split


REPORT_DIR = PROJECT_ROOT / "ml" / "reports" / "transformer_v1"
BASELINE, TRANSFORMER = "baseline_v2", "transformer"
TITLES = {
    "final_test": "Final test: new synthetic sentences",
    "earlier_test": "Earlier test set",
    "validation": "Version 2 validation",
}
NOTES = {
    "final_test": "Written before the transformer was trained and used for no choice. "
    "**This is the main result.**",
    "earlier_test": "The test set of the version 2 baseline. It was not used for the "
    "transformer, but its sentences and the baseline's errors on them were already "
    "known.",
    "validation": "Used to choose both models, which favours them, so it is not a "
    "final result.",
}


def make_records(
    rows: list[Row], probabilities: np.ndarray, labels: list[str], positive: str
) -> list[dict]:
    """Attach predictions to rows. Columns follow the order of `labels`."""
    records = []
    for row, values in zip(rows, probabilities, strict=True):
        predicted = labels[int(np.argmax(values))]
        records.append({
            **row,
            "predicted": predicted,
            "distress_probability": float(values[labels.index(positive)]),
            "category": categorize(row["label"], predicted, positive),
        })
    return records


def score(records: list[dict], labels: list[str], positive: str, seed: int = 42) -> dict:
    """Every measure for one model on one set."""
    actual = [record["label"] for record in records]
    predicted = [record["predicted"] for record in records]
    return {
        "metrics": metrics({
            "labels": labels,
            "measures": {"All": measure(records, positive, seed)},
            "classification": classification_report(
                actual, predicted, labels=labels, output_dict=True, zero_division=0
            ),
            "confusion": {
                "All": confusion_matrix(actual, predicted, labels=labels).tolist()
            },
        }),
        "languages": {
            language: measure(
                [r for r in records if r["language"] == language], positive, seed
            )
            for language in sorted({record["language"] for record in records})
        },
        "subgroups": subgroups(records, positive),
        "contrast_pairs": pairs_solved(records),
    }


def evaluate(models: dict, sets: dict[str, list[Row]], labels, positive) -> dict:
    """Score each model. `models` maps a name to a function from texts to columns."""
    result = {}
    for name, rows in sets.items():
        texts = [row["text"] for row in rows]
        records = {
            model: make_records(rows, predict(texts), labels, positive)
            for model, predict in models.items()
        }
        result[name] = {
            "records": records,
            **{model: score(items, labels, positive) for model, items in records.items()},
            "comparison": compare(records[BASELINE], records[TRANSFORMER]),
        }
    return result


def time_model(predict, texts: list[str], synchronize=lambda: None) -> dict:
    """Milliseconds per text, one at a time and in batches of 32."""
    predict(texts[:8])  # The first calls are slower and are not counted.
    for text in texts[:8]:
        predict([text])
    single = []
    for text in texts:
        synchronize()
        started = time.perf_counter()
        predict([text])
        synchronize()
        single.append(1000 * (time.perf_counter() - started))
    batched = []
    for _ in range(5):
        started = time.perf_counter()
        predict(texts)
        synchronize()
        batched.append(1000 * (time.perf_counter() - started) / len(texts))
    return {
        "single_text_median_ms": median(single),
        "single_text_95th_percentile_ms": float(np.percentile(single, 95)),
        "batched_ms_per_text": median(batched),
    }


def benchmark(baseline, texts: list[str]) -> dict:
    """Measure speed, size and GPU memory on this computer."""
    path = model_path()
    result = {
        "computer": {
            "processor": platform.processor(),
            "cpu_threads": torch.get_num_threads(),
            "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        },
        "texts": len(texts),
        BASELINE: {
            "disk_mb": path.stat().st_size / 2**20,
            "cpu": time_model(baseline.pipeline.predict_proba, texts),
        },
        TRANSFORMER: {
            "disk_mb": sum(
                f.stat().st_size for f in MODEL_DIR.iterdir() if f.is_file()
            ) / 2**20,
        },
    }
    for device in ("cpu", "cuda"):
        if device == "cuda" and not torch.cuda.is_available():
            continue
        gpu = device == "cuda"
        if gpu:
            gc.collect()
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
        started = time.perf_counter()
        model = load_transformer(device=device)
        loading = time.perf_counter() - started
        result[TRANSFORMER][device] = {
            "load_seconds": loading,
            **time_model(
                model.predict_proba, texts,
                torch.cuda.synchronize if gpu else lambda: None,
            ),
        }
        if gpu:
            result[TRANSFORMER][device]["peak_gpu_mb"] = (
                torch.cuda.max_memory_allocated() / 2**20
            )
        del model
    return result


def write_summary(result: dict, name: str) -> str:
    """Describe the results. Every number comes from `result`."""
    titles = {BASELINE: "TF-IDF baseline (version 2)", TRANSFORMER: "Transformer"}

    def show(value) -> str:
        return f"{value:.3f}" if isinstance(value, float) else str(value)

    def span(values: dict) -> str:
        return f"{values['accuracy_low']:.2f}–{values['accuracy_high']:.2f}"

    parts = [
        "# Transformer experiment: evaluation",
        "**All data is synthetic:** fictional sentences written by an AI assistant and "
        "not reviewed by experts. The labels are not diagnoses, and these results do "
        "not show clinical or real-world accuracy.",
        f"Transformer: `{name}`. Created by `python -m "
        "ml.evaluation.evaluate_transformer`; edits will be overwritten. Compare models "
        "within one table only, because the sets contain different sentences.",
    ]
    for key, data in result.items():
        both = [data[model] for model in titles]
        comparison = data["comparison"]
        measures = [
            ("Accuracy", "accuracy"), ("Macro precision", "macro_precision"),
            ("Macro recall", "macro_recall"), ("Macro F1", "macro_f1"),
            ("Weighted F1", "weighted_f1"), ("Precision, distress", "distress_precision"),
            ("Recall, distress", "distress_recall"), ("ROC AUC", "roc_auc"),
            ("False positives", "false_positives"), ("False negatives", "false_negatives"),
        ]
        matrix = data[TRANSFORMER]["metrics"]["confusion_matrix"]
        languages = data[TRANSFORMER]["languages"]
        parts += [
            f"## {TITLES[key]} ({comparison['rows']} rows)",
            NOTES[key],
            _table(
                ["Measure", *titles.values()],
                [[label, *(show(item["metrics"][m]) for item in both)]
                 for label, m in measures]
                + [["Accuracy, 95% range", *(span(item["metrics"]) for item in both)]],
            ),
            f"On these identical rows, both models were right on "
            f"{comparison['both_correct']}, only the baseline on "
            f"{comparison['only_first_correct']}, only the transformer on "
            f"{comparison['only_second_correct']} and neither on "
            f"{comparison['both_wrong']}. The transformer's accuracy differs by "
            f"{100 * comparison['accuracy_difference']:+.1f} points (95% range "
            f"{100 * comparison['difference_low']:+.1f} to "
            f"{100 * comparison['difference_high']:+.1f}).",
            "### Transformer: confusion matrix and classes",
            _table(
                ["Actual", *(f"Predicted {label}" for label in matrix["labels"])],
                [[label, *row] for label, row in zip(matrix["labels"], matrix["counts"])],
            ),
            _table(
                ["Class", "Precision", "Recall", "F1", "Rows"],
                [
                    [label, f"{c['precision']:.3f}", f"{c['recall']:.3f}",
                     f"{c['f1-score']:.3f}", int(c["support"])]
                    for label, c in data[TRANSFORMER]["metrics"]["per_class"].items()
                ],
            ),
            "### By language",
            _table(
                ["Language", "Baseline accuracy", "Transformer accuracy (95% range)",
                 "Transformer macro F1", "Transformer false positives",
                 "Transformer false negatives"],
                [
                    [language, f"{data[BASELINE]['languages'][language]['accuracy']:.2f}",
                     f"{m['accuracy']:.2f} ({span(m)})", f"{m['macro_f1']:.2f}",
                     m["false_positives"], m["false_negatives"]]
                    for language, m in languages.items()
                ],
            ),
            "### By negation and category",
            _table(
                ["Group", *(f"{title}: correct" for title in titles.values())],
                [
                    [group.removeprefix("category: "),
                     *(f"{g['correct']} of {g['rows']} ({g['accuracy']:.0%})"
                       for item in both for g in [item["subgroups"][group]])]
                    for group in data[TRANSFORMER]["subgroups"]
                ],
            ),
            "### Contrast pairs",
            _table(
                ["Model", "Pairs", "Both right", "Same label for both"],
                [
                    [title, pairs["pairs"], pairs["both_correct"],
                     pairs["same_label_for_both"]]
                    for model, title in titles.items()
                    for pairs in [data[model]["contrast_pairs"]]
                ],
            ),
        ]
        for category, heading in (
            (FALSE_POSITIVE, "false positives"), (FALSE_NEGATIVE, "false negatives")
        ):
            errors = [
                r for r in data["records"][TRANSFORMER] if r["category"] == category
            ]
            parts.append(f"### Transformer {heading} ({len(errors)})")
            if errors:
                parts.append(_table(
                    ["Scenario", "Language", "Synthetic sentence", "Distress probability"],
                    [[r["scenario_id"], r["language"], r["text"],
                      f"{r['distress_probability']:.2f}"] for r in errors],
                ))
    return "\n\n".join(parts) + "\n"


def write_reports(result: dict, name: str, directory: Path = REPORT_DIR) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)

    def rounded(value):
        if isinstance(value, dict):
            return {key: rounded(item) for key, item in value.items()}
        return round(value, 4) if isinstance(value, float) else value

    paths = []
    for key, data in result.items():
        path = directory / f"{key}_predictions.csv"
        rows = [
            {
                "scenario_id": one["scenario_id"], "text": one["text"],
                "language": one["language"], "actual_label": one["label"],
                **{
                    f"{model}_{field}": rounded(record[source])
                    for model, record in ((BASELINE, one), (TRANSFORMER, two))
                    for field, source in (
                        ("label", "predicted"),
                        ("distress_probability", "distress_probability"),
                        ("category", "category"),
                    )
                },
                "data": SYNTHETIC,
            }
            for one, two in zip(*(data["records"][m] for m in (BASELINE, TRANSFORMER)))
        ]
        # The byte order mark makes Excel show Hindi correctly.
        with path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        paths.append(path)
    scores = {
        key: {part: value for part, value in data.items() if part != "records"}
        for key, data in result.items()
    }
    for path, text in (
        (directory / "summary.md", write_summary(result, name)),
        (directory / "metrics.json", json.dumps(
            {"data": SYNTHETIC, "transformer": name, **rounded(scores)},
            indent=2, ensure_ascii=False) + "\n"),
    ):
        path.write_text(text, encoding="utf-8", newline="\n")
        paths.append(path)
    return paths


def main() -> None:
    baseline, transformer = load_model(model_path()), load_transformer()
    expected = load_manifest(SPLITS_DIR)["dataset_fingerprint"]
    for model in (baseline, transformer):
        if model.metadata["dataset_fingerprint"] != expected:
            raise DatasetError(
                f"{model.metadata['model_name']} was trained on different data"
            )
    labels = transformer.metadata["labels"]
    columns = [list(baseline.pipeline.classes_).index(label) for label in labels]
    sets = {
        "final_test": load_split("test", TEST_V3_DIR),
        "earlier_test": load_split("test", TEST_V2_DIR),
        "validation": load_split("validation", SPLITS_DIR),
    }
    result = evaluate(
        {
            BASELINE: lambda texts: baseline.pipeline.predict_proba(texts)[:, columns],
            TRANSFORMER: transformer.predict_proba,
        },
        sets, labels, transformer.metadata["positive_label"],
    )
    name = transformer.metadata["model_name"]
    paths = write_reports(result, name)
    for key, data in result.items():
        print(f"{key} (synthetic)")
        for model in (BASELINE, TRANSFORMER):
            scores = data[model]["metrics"]
            print(
                f"  {model:<12} accuracy {scores['accuracy']:.4f}  "
                f"macro F1 {scores['macro_f1']:.4f}"
            )
    del transformer
    speed = benchmark(baseline, [row["text"] for row in sets["final_test"]])
    path = REPORT_DIR / "benchmark.json"
    path.write_text(json.dumps(speed, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(speed, indent=2))
    print(f"Saved {len(paths) + 1} files in {REPORT_DIR.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
