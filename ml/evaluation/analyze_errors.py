"""Explain where the saved baseline goes wrong on the validation split.

    python -m ml.evaluation.analyze_errors

Reads the saved model and never changes it. Predictions are made for validation
sentences only. The training split is used to count words, and the test split is
not used. All data is synthetic, so nothing here describes real use.
"""

import csv
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import correlation, mean

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from ai_engine.nlp.text_preprocessing import NEGATIONS
from ml.inference.predictor import LoadedModel, load_model, predict_text
from ml.utils.dataset_loader import PROJECT_ROOT, DatasetError, Row
from ml.utils.preprocessing import clean_text
from ml.utils.splitting import load_manifest, load_split


REPORT_DIR = PROJECT_ROOT / "ml" / "reports" / "error_analysis"
SYNTHETIC = "synthetic"
CORRECT, FALSE_POSITIVE, FALSE_NEGATIVE = (
    "correct", "false_positive", "false_negative"
)
WORD_GROUPS = {
    "negation": NEGATIONS,
    "first person": frozenset(
        "i me my mine myself am मैं मैंने मुझे मुझ मुझसे मेरा मेरी मेरे हूँ "
        "main maine mujhe mujh mujhse mera meri mere hoon".split()
    ),
}
LENGTH_BANDS = {"up to 9 words": (0, 9), "10 to 12": (10, 12), "13 or more": (13, 999)}
# Summary tables skip words seen in fewer validation sentences than this.
MIN_WORD_ROWS = 3


class Words:
    """Splits text exactly as the model's own word features do."""

    def __init__(self, model: LoadedModel):
        features = dict(model.pipeline.named_steps["features"].transformer_list)
        self.pattern = re.compile(features["word"].token_pattern)

    def find(self, text: str) -> list[str]:
        return [word.lower() for word in self.pattern.findall(clean_text(text))]

    def remove(self, text: str, words) -> str:
        return clean_text(self.pattern.sub(
            lambda match: "" if match.group().lower() in words else match.group(),
            clean_text(text),
        ))


def categorize(actual: str, predicted: str, positive: str) -> str:
    """A false positive is another sentence marked as distress."""
    if actual == predicted:
        return CORRECT
    return FALSE_POSITIVE if predicted == positive else FALSE_NEGATIVE


def distress_probabilities(
    model: LoadedModel, texts: list[str], positive: str
) -> list[float]:
    column = list(model.pipeline.classes_).index(positive)
    return [float(values[column]) for values in model.pipeline.predict_proba(texts)]


def predict_rows(model: LoadedModel, rows: list[Row], positive: str) -> list[dict]:
    """Predict each row, and measure what removing each word does to it."""
    words = Words(model)
    records = []
    for row in rows:
        result = predict_text(row["text"], model)
        if result["label"] is None:
            raise DatasetError(f"No prediction for {row['text']!r}: {result['message']}")
        found = sorted(set(words.find(row["text"])))
        full = result["probabilities"][positive]
        without = distress_probabilities(
            model, [words.remove(row["text"], {word}) for word in found], positive
        )
        effects = {word: full - value for word, value in zip(found, without)}
        # Largest first, in the direction of the label that was predicted.
        sign = 1 if result["label"] == positive else -1
        ranked = sorted(effects, key=lambda word: (-sign * effects[word], word))
        records.append({
            **row,
            "predicted": result["label"],
            "probability": result["probabilities"][result["label"]],
            "distress_probability": full,
            "category": categorize(row["label"], result["label"], positive),
            "words": words.find(row["text"]),
            "effects": effects,
            "strongest_words": [w for w in ranked[:3] if sign * effects[w] > 0],
        })
    return records


def accuracy_range(records: list[dict], seed: int, repeats: int = 2000) -> list[float]:
    """95% bootstrap range.

    Whole scenarios are drawn, because translations of one sentence are not
    independent of each other.
    """
    scenarios = defaultdict(list)
    for record in records:
        scenarios[record["scenario_id"]].append(record["category"] == CORRECT)
    groups = list(scenarios.values())
    chooser = random.Random(seed)
    values = sorted(
        mean(hit for group in chooser.choices(groups, k=len(groups)) for hit in group)
        for _ in range(repeats)
    )
    return [values[int(repeats * 0.025)], values[int(repeats * 0.975) - 1]]


def measure(records: list[dict], positive: str, seed: int) -> dict:
    actual = [record["label"] for record in records]
    predicted = [record["predicted"] for record in records]
    values = [record["distress_probability"] for record in records]
    categories = Counter(record["category"] for record in records)
    options = {"pos_label": positive, "zero_division": 0}
    low, high = accuracy_range(records, seed)

    def average(is_positive: bool) -> float:
        return mean(
            value for value, label in zip(values, actual)
            if (label == positive) == is_positive
        )

    return {
        "rows": len(records),
        "correct": categories[CORRECT],
        "false_positives": categories[FALSE_POSITIVE],
        "false_negatives": categories[FALSE_NEGATIVE],
        "accuracy": accuracy_score(actual, predicted),
        "accuracy_low": low,
        "accuracy_high": high,
        "macro_f1": f1_score(actual, predicted, average="macro", zero_division=0),
        "distress_precision": precision_score(actual, predicted, **options),
        "distress_recall": recall_score(actual, predicted, **options),
        "roc_auc": roc_auc_score([label == positive for label in actual], values),
        "mean_probability_distress_rows": average(True),
        "mean_probability_other_rows": average(False),
    }


def study_word_group(
    model: LoadedModel,
    group: frozenset,
    records: list[dict],
    train_rows: list[Row],
    positive: str,
) -> dict:
    """Count a group of words by label, and see what removing them changes."""
    words = Words(model)

    def count(rows: list[dict]) -> dict:
        result = {}
        for name, is_positive in (("distress", True), ("other", False)):
            chosen = [r for r in rows if (r["label"] == positive) == is_positive]
            having = [r for r in chosen if group & set(words.find(r["text"]))]
            result[name] = {
                "rows": len(chosen),
                "with_word": len(having),
                "marked_distress_with": sum(
                    r.get("predicted") == positive for r in having
                ),
                "marked_distress_without": sum(
                    r.get("predicted") == positive for r in chosen if r not in having
                ),
            }
        return result

    affected = [r for r in records if group & set(r["words"])]
    after = distress_probabilities(
        model, [words.remove(r["text"], group) for r in affected], positive
    ) if affected else []
    changes = [r["distress_probability"] - value for r, value in zip(affected, after)]
    lost = [
        r for r, value in zip(affected, after)
        if r["predicted"] == positive and value < 0.5
    ]
    return {
        "train": count(train_rows),
        "validation": count(records),
        "rows_with_word": len(affected),
        "raises_distress": sum(change > 0 for change in changes),
        "mean_change": mean(changes) if changes else 0.0,
        "no_longer_distress": len(lost),
        "no_longer_distress_was_correct": sum(r["category"] == CORRECT for r in lost),
    }


def study_length(records: list[dict], positive: str) -> dict:
    """Compare length with the prediction, also within each true label."""

    def relation(chosen: list[dict]) -> float | None:
        lengths = [len(record["text"].split()) for record in chosen]
        values = [record["distress_probability"] for record in chosen]
        if len(set(lengths)) < 2 or len(set(values)) < 2:
            return None
        return correlation(lengths, values)

    bands = {}
    for name, (low, high) in LENGTH_BANDS.items():
        chosen = [r for r in records if low <= len(r["text"].split()) <= high]
        if chosen:
            bands[name] = {
                "rows": len(chosen),
                "distress_rows": sum(r["label"] == positive for r in chosen),
                "marked_distress": sum(r["predicted"] == positive for r in chosen),
                "accuracy": mean(r["category"] == CORRECT for r in chosen),
            }
    return {
        "all": relation(records),
        "distress": relation([r for r in records if r["label"] == positive]),
        "other": relation([r for r in records if r["label"] != positive]),
        "bands": bands,
    }


def study_words(
    model: LoadedModel, records: list[dict], train_rows: list[Row], positive: str
) -> list[dict]:
    """Average effect of each validation word, next to its training counts."""
    words = Words(model)
    in_training = {True: Counter(), False: Counter()}
    for row in train_rows:
        in_training[row["label"] == positive].update(
            (row["language"], word) for word in set(words.find(row["text"]))
        )
    effects = defaultdict(list)
    for record in records:
        for word, effect in record["effects"].items():
            effects[record["language"], word].append(effect)
    result = [
        {
            "language": language,
            "word": word,
            "validation_rows": len(values),
            "mean_effect": mean(values),
            "train_distress_rows": in_training[True][language, word],
            "train_other_rows": in_training[False][language, word],
        }
        for (language, word), values in effects.items()
    ]
    return sorted(
        result, key=lambda item: (item["language"], -item["mean_effect"], item["word"])
    )


def analyze(
    model: LoadedModel, rows: list[Row], train_rows: list[Row], seed: int = 42
) -> dict:
    """Return every result that the reports are written from."""
    labels, positive = model.metadata["labels"], model.metadata["positive_label"]
    records = predict_rows(model, rows, positive)
    actual = [record["label"] for record in records]
    predicted = [record["predicted"] for record in records]
    languages = sorted({record["language"] for record in records})
    parts = {
        "All": records,
        **{name: [r for r in records if r["language"] == name] for name in languages},
    }
    seen = {
        name: {
            word for row in train_rows if row["language"] == name
            for word in Words(model).find(row["text"])
        }
        for name in languages
    }
    measures = {name: measure(part, positive, seed) for name, part in parts.items()}
    measures["All"]["unseen_words"] = None  # Vocabulary is counted per language.
    for name in languages:
        tokens = [word for record in parts[name] for word in record["words"]]
        measures[name]["unseen_words"] = mean(word not in seen[name] for word in tokens)
    scenarios = defaultdict(int)
    for record in records:
        scenarios[record["scenario_id"]] += record["category"] != CORRECT
    return {
        "model_name": model.metadata["model_name"],
        "dataset_version": model.metadata["dataset_version"],
        "labels": labels,
        "positive": positive,
        "records": records,
        "measures": measures,
        "confusion": {
            name: confusion_matrix(
                [r["label"] for r in part], [r["predicted"] for r in part], labels=labels
            ).tolist()
            for name, part in parts.items()
        },
        "classification": classification_report(
            actual, predicted, labels=labels, output_dict=True, zero_division=0
        ),
        "groups": {
            name: study_word_group(model, group, records, train_rows, positive)
            for name, group in WORD_GROUPS.items()
        },
        "length": study_length(records, positive),
        "words": study_words(model, records, train_rows, positive),
        "errors_per_scenario": Counter(scenarios.values()),
    }


def _table(header: list[str], rows: list[list]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(map(str, line)) + " |" for line in lines)


def write_summary(result: dict) -> str:
    """Describe the results. Every number comes from `result`."""
    total = result["measures"]["All"]
    languages = [name for name in result["measures"] if name != "All"]
    labels = result["labels"]
    records = result["records"]
    errors = [record for record in records if record["category"] != CORRECT]
    values = [record["distress_probability"] for record in records]

    def points(value: float) -> str:
        return f"{100 * value:+.1f}"

    def relation(value: float | None) -> str:
        return "not available" if value is None else f"{value:+.2f}"

    parts = [
        "# Baseline error analysis",
        "**All data is synthetic:** fictional sentences written by an AI assistant and "
        "not reviewed by experts. The labels are not diagnoses, and these results do "
        "not show how the model would perform on real text.",
        f"Model: `{result['model_name']}`. Data: validation split of "
        f"`{result['dataset_version']}`, {total['rows']} rows. The test split was not "
        "used. Created by `python -m ml.evaluation.analyze_errors`; edits will be "
        "overwritten.",
        "A *false positive* is a sentence without distress that was marked as distress. "
        "A *false negative* is a distress sentence that was missed.",
        "## Overall",
        f"{total['correct']} of {total['rows']} predictions were correct "
        f"({total['accuracy']:.1%}; 95% range {total['accuracy_low']:.0%} to "
        f"{total['accuracy_high']:.0%}), with {total['false_positives']} false "
        f"positives and {total['false_negatives']} false negatives. Macro F1 was "
        f"{total['macro_f1']:.3f}.",
        _table(
            ["Actual", *(f"Predicted {label}" for label in labels)],
            [[label, *counts] for label, counts in zip(labels, result["confusion"]["All"])],
        ),
        f"Distress probabilities run from {min(values):.2f} to {max(values):.2f}, and "
        f"{sum(abs(value - 0.5) <= 0.02 for value in values)} of {len(values)} are "
        "within 0.02 of the 0.5 cut-off. They should not be read as confidence.",
        "## By language",
        _table(
            ["Language", "Accuracy (95% range)", "Macro F1", "False positives",
             "False negatives", "ROC AUC", "Mean distress probability: distress / other",
             "Words not in training"],
            [
                [
                    name, f"{m['accuracy']:.2f} ({m['accuracy_low']:.2f}–"
                    f"{m['accuracy_high']:.2f})", f"{m['macro_f1']:.2f}",
                    m["false_positives"], m["false_negatives"], f"{m['roc_auc']:.2f}",
                    f"{m['mean_probability_distress_rows']:.3f} / "
                    f"{m['mean_probability_other_rows']:.3f}",
                    f"{m['unseen_words']:.0%}",
                ]
                for name in languages for m in [result["measures"][name]]
            ],
        ),
        "ROC AUC ignores the cut-off: 1 means every distress sentence ranks above every "
        "other one, and 0.5 is chance.",
        "Each scenario appears once per language. Scenarios by number of wrong "
        "translations: "
        + ", ".join(
            f"{count} with {wrong}"
            for wrong, count in sorted(result["errors_per_scenario"].items())
        ) + ".",
        "## Possible shortcuts",
        "To test what the model relies on, words were removed from validation sentences "
        "and the prediction repeated. Effects are in percentage points of distress "
        "probability. They describe the model, not a cause of distress.",
    ]

    for name, group in result["groups"].items():
        parts.append(f"### {name.capitalize()} words")
        parts.append(_table(
            ["Split", "Distress sentences with one", "Other sentences with one"],
            [
                [
                    split.capitalize(),
                    *(
                        f"{c['with_word']} of {c['rows']} ({c['with_word'] / c['rows']:.0%})"
                        for c in (group[split]["distress"], group[split]["other"])
                    ),
                ]
                for split in ("train", "validation")
            ],
        ))
        distress = group["validation"]["distress"]
        other = group["validation"]["other"]
        without = distress["rows"] - distress["with_word"]
        parts.append(
            f"- Distress sentences found: {distress['marked_distress_with']} of "
            f"{distress['with_word']} with such a word, "
            f"{distress['marked_distress_without']} of {without} without.\n"
            + (
                f"- Other sentences wrongly marked: {other['marked_distress_with']} of "
                f"{other['with_word']} with such a word, "
                f"{other['marked_distress_without']} of "
                f"{other['rows'] - other['with_word']} without.\n"
                if other["with_word"] else
                "- **Not measured:** no other sentence in validation has such a word, so "
                "the scores above cannot show false positives caused by them.\n"
            )
            + f"- Removing these words lowered the distress probability in "
            f"{group['raises_distress']} of {group['rows_with_word']} sentences, by "
            f"{100 * group['mean_change']:.1f} points on average. "
            f"{group['no_longer_distress']} were then no longer marked as distress, of "
            f"which {group['no_longer_distress_was_correct']} had been correct."
        )

    length = result["length"]
    parts += [
        "### Sentence length",
        _table(
            ["Length", "Rows", "Really distress", "Marked as distress", "Accuracy"],
            [
                [name, b["rows"], b["distress_rows"], b["marked_distress"],
                 f"{b['accuracy']:.2f}"]
                for name, b in length["bands"].items()
            ],
        ),
        "Correlation between length and distress probability: "
        f"{relation(length['all'])} overall, {relation(length['distress'])} within "
        f"distress sentences and {relation(length['other'])} within the others. Length "
        "is not an input to the model. A link that exists overall but is weak within "
        "each label mostly reflects that distress sentences in the data are longer.",
        "### Keywords by language",
        f"Words in at least {MIN_WORD_ROWS} validation sentences. Training counts are "
        "sentences with the word, distress / other. `word_effects.csv` has every word.",
    ]
    for name in languages:
        items = [
            item for item in result["words"]
            if item["language"] == name and item["validation_rows"] >= MIN_WORD_ROWS
        ]
        raising = [item for item in items if item["mean_effect"] > 0][:6]
        lowering = [item for item in reversed(items) if item["mean_effect"] < 0][:6]
        parts.append(_table(
            [name, "Effect", "Validation sentences", "Training: distress / other"],
            [
                [item["word"], points(item["mean_effect"]), item["validation_rows"],
                 f"{item['train_distress_rows']} / {item['train_other_rows']}"]
                for item in raising + lowering
            ],
        ))

    for category, title in (
        (FALSE_POSITIVE, "False positives"), (FALSE_NEGATIVE, "False negatives")
    ):
        chosen = [record for record in errors if record["category"] == category]
        parts.append(f"## {title} ({len(chosen)})")
        if chosen:
            parts.append(_table(
                ["Scenario", "Language", "Synthetic sentence", "Distress probability",
                 "Words that pushed most towards the error"],
                [
                    [r["scenario_id"], r["language"], r["text"].replace("|", "\\|"),
                     f"{r['distress_probability']:.3f}", ", ".join(r["strongest_words"])]
                    for r in chosen
                ],
            ))
    return "\n\n".join(parts) + "\n"


def write_csv_reports(result: dict, directory: Path) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)

    def rounded(value):
        return round(value, 4) if isinstance(value, float) else value

    def write_csv(name: str, rows: list[dict]) -> Path:
        columns = list(dict.fromkeys(key for row in rows for key in row))
        path = directory / name
        # The byte order mark makes Excel show Hindi correctly.
        with path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(
                {key: rounded(value) for key, value in row.items()} for row in rows
            )
        return path

    note = {"data": SYNTHETIC}
    return [
        write_csv("predictions.csv", [
            {
                "scenario_id": record["scenario_id"],
                "text": record["text"],
                "actual_label": record["label"],
                "predicted_label": record["predicted"],
                "prediction_probability": record["probability"],
                "distress_probability": record["distress_probability"],
                "language": record["language"],
                "error_category": record["category"],
                "strongest_words": ", ".join(record["strongest_words"]),
                **note,
            }
            for record in result["records"]
        ]),
        write_csv("confusion_matrix.csv", [
            {
                "language": name, "actual_label": label,
                **{f"predicted_{k}": n for k, n in zip(result["labels"], counts)}, **note,
            }
            for name, matrix in result["confusion"].items()
            for label, counts in zip(result["labels"], matrix)
        ]),
        write_csv("classification_report.csv", [
            {"class": name, **result["classification"][name], **note}
            for name in (*result["labels"], "macro avg", "weighted avg")
        ]),
        write_csv("language_report.csv", [
            {"language": name, **values, **note}
            for name, values in result["measures"].items()
        ]),
        write_csv("word_effects.csv", [{**item, **note} for item in result["words"]]),
    ]


def write_reports(result: dict, directory: Path = REPORT_DIR) -> list[Path]:
    paths = write_csv_reports(result, directory)
    summary = directory / "summary.md"
    summary.write_text(write_summary(result), encoding="utf-8", newline="\n")
    return [*paths, summary]


def main() -> None:
    model = load_model()
    if model.metadata["dataset_fingerprint"] != load_manifest()["dataset_fingerprint"]:
        raise DatasetError("The model was trained on a different dataset version")
    result = analyze(model, load_split("validation"), load_split("train"))
    paths = write_reports(result)
    print(f"{result['model_name']} on synthetic validation data")
    for name, values in result["measures"].items():
        print(
            f"  {name:<9}{values['rows']:>3} rows  accuracy {values['accuracy']:.4f}  "
            f"false positives {values['false_positives']:>2}  "
            f"false negatives {values['false_negatives']:>2}"
        )
    for path in paths:
        print(f"Saved: {path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
