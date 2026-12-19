"""Evaluate the version 2 baseline and compare it with version 1.

    python -m ml.evaluation.evaluate_baseline_v2

Both models are only read. They are compared on identical rows. All data is
synthetic, so nothing here describes real use.
"""

import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, pstdev

from ai_engine.nlp.text_preprocessing import NEGATIONS, tokenize_text
from ml.evaluation.analyze_errors import (
    CORRECT,
    FALSE_NEGATIVE,
    FALSE_POSITIVE,
    MIN_WORD_ROWS,
    _table,
    analyze,
    write_csv_reports,
)
from ml.inference.predictor import LoadedModel, load_model
from ml.training.prepare_data_v2 import SPLITS_DIR
from ml.training.prepare_test_v2 import TEST_DIR
from ml.training.train_baseline_v2 import model_path
from ml.utils.dataset_loader import PROJECT_ROOT, DatasetError, Row
from ml.utils.splitting import load_manifest, load_split


REPORT_DIR = PROJECT_ROOT / "ml" / "reports" / "baseline_v2"
VALIDATION, TEST = "validation", "independent_test"
CATEGORIES = {
    "A": "No distress, with negation",
    "B": "Distress, no negation",
    "C": "Everyday, no distress",
    "E": "Distress, with negation",
    "X": "Contrast pairs",
}


def metrics(result: dict) -> dict:
    """Collect the standard scores from an `analyze` result."""
    classes = result["classification"]
    return {
        **result["measures"]["All"],
        "macro_precision": classes["macro avg"]["precision"],
        "macro_recall": classes["macro avg"]["recall"],
        "weighted_f1": classes["weighted avg"]["f1-score"],
        "per_class": {label: classes[label] for label in result["labels"]},
        "confusion_matrix": {
            "labels": result["labels"], "counts": result["confusion"]["All"]
        },
    }


def subgroups(records: list[dict], positive: str) -> dict[str, dict]:
    """Accuracy for each label with and without negation, and each category."""
    groups = defaultdict(list)
    for record in records:
        label = "distress" if record["label"] == positive else "no distress"
        negated = NEGATIONS & set(tokenize_text(record["text"]))
        found = "with negation" if negated else "without negation"
        groups[f"{label}, {found}"].append(record)
        groups[f"{label}, {found}, {record['language']}"].append(record)
        source, _, rest = record["scenario_id"].rpartition("-")
        groups[
            f"category: {CATEGORIES[rest[0]]}" if source
            else "category: Version 1 sentences"
        ].append(record)
    return {
        name: {
            "rows": len(items),
            "correct": sum(r["category"] == CORRECT for r in items),
            "accuracy": mean(r["category"] == CORRECT for r in items),
        }
        for name, items in sorted(groups.items())
    }


def word_reliance(result: dict) -> dict[str, dict]:
    """Effect of removing word groups, also relative to the model's spread.

    One model may keep all probabilities near 0.5 and another use the whole
    range, so raw changes cannot be compared between models.
    """
    spread = pstdev(record["distress_probability"] for record in result["records"])
    keys = (
        "rows_with_word", "raises_distress", "mean_change",
        "no_longer_distress", "no_longer_distress_was_correct",
    )
    return {
        name: {
            **{key: values[key] for key in keys},
            "relative_change": values["mean_change"] / spread if spread else 0.0,
        }
        for name, values in result["groups"].items()
    }


def pairs_solved(records: list[dict]) -> dict:
    """Count contrast pairs in which both sentences are right.

    Giving both the same label, whatever it is, solves none of them.
    """
    pairs = defaultdict(list)
    for record in records:
        if record["scenario_id"].rpartition("-")[2].startswith("X"):
            pairs[record["scenario_id"], record["language"]].append(record)
    return {
        "pairs": len(pairs),
        "both_correct": sum(
            all(r["category"] == CORRECT for r in pair) for pair in pairs.values()
        ),
        "same_label_for_both": sum(
            len({r["predicted"] for r in pair}) == 1 for pair in pairs.values()
        ),
    }


def compare(
    first: list[dict], second: list[dict], seed: int = 42, repeats: int = 2000
) -> dict:
    """Compare two models on identical rows, with a 95% range for the difference.

    The range comes from drawing whole scenarios, because their rows are related.
    """
    if [(r["text"], r["label"]) for r in first] != [
        (r["text"], r["label"]) for r in second
    ]:
        raise DatasetError("The models were not given identical rows")
    scenarios = defaultdict(list)
    outcomes = Counter()
    for one, two in zip(first, second):
        hits = one["category"] == CORRECT, two["category"] == CORRECT
        outcomes[hits] += 1
        scenarios[one["scenario_id"]].append(hits[1] - hits[0])
    groups = list(scenarios.values())
    chooser = random.Random(seed)
    values = sorted(
        mean(value for group in chooser.choices(groups, k=len(groups)) for value in group)
        for _ in range(repeats)
    )
    return {
        "rows": len(first),
        "both_correct": outcomes[True, True],
        "only_first_correct": outcomes[True, False],
        "only_second_correct": outcomes[False, True],
        "both_wrong": outcomes[False, False],
        "accuracy_difference": mean(v for group in groups for v in group),
        "difference_low": values[int(repeats * 0.025)],
        "difference_high": values[int(repeats * 0.975) - 1],
    }


def evaluate(
    model_1: LoadedModel,
    model_2: LoadedModel,
    sets: dict[str, list[Row]],
    train_1: list[Row],
    train_2: list[Row],
) -> dict:
    """Run both models on every set. Training rows are used to count words only."""
    result = {}
    for name, rows in sets.items():
        one = analyze(model_1, rows, train_1)
        two = analyze(model_2, rows, train_2)
        result[name] = {
            "analysis": {"version_1": one, "version_2": two},
            **{
                version: {
                    "model_name": item["model_name"],
                    "metrics": metrics(item),
                    "languages": {
                        language: values for language, values in item["measures"].items()
                        if language != "All"
                    },
                    "subgroups": subgroups(item["records"], item["positive"]),
                    "contrast_pairs": pairs_solved(item["records"]),
                    "word_removal": word_reliance(item),
                    "length_correlation": {
                        key: item["length"][key] for key in ("all", "distress", "other")
                    },
                }
                for version, item in (("version_1", one), ("version_2", two))
            },
            "comparison": compare(one["records"], two["records"]),
        }
    return result


def write_summary(result: dict) -> str:
    """Describe the results. Every number comes from `result`."""
    titles = {VALIDATION: "Version 2 validation", TEST: "Independent synthetic test"}
    versions = {"version_1": "Version 1 model", "version_2": "Version 2 model"}

    def ratio(item: dict) -> str:
        return f"{item['correct']} of {item['rows']} ({item['accuracy']:.0%})"

    parts = [
        "# Baseline version 2: evaluation",
        "**All data is synthetic:** fictional sentences written by an AI assistant and "
        "not reviewed by experts. The labels are not diagnoses, and these results do "
        "not show clinical or real-world accuracy.",
        "Created by `python -m ml.evaluation.evaluate_baseline_v2`; edits will be "
        "overwritten. Compare models within one table only: the two sets have different "
        "sentences, so their scores are not equivalent. Version 2 validation was used "
        "to choose the version 2 model, which favours that model slightly. The "
        "independent test was not used for any choice.",
    ]
    for name, title in titles.items():
        data = result[name]
        both = [data[version] for version in versions]
        comparison = data["comparison"]
        scores = [
            ("Accuracy", "accuracy"), ("Macro precision", "macro_precision"),
            ("Macro recall", "macro_recall"), ("Macro F1", "macro_f1"),
            ("Weighted F1", "weighted_f1"),
            ("Precision, distress", "distress_precision"),
            ("Recall, distress", "distress_recall"), ("ROC AUC", "roc_auc"),
            ("False positives", "false_positives"),
            ("False negatives", "false_negatives"),
        ]

        def show(value) -> str:
            return f"{value:.3f}" if isinstance(value, float) else str(value)

        def span(values: dict) -> str:
            return f"{values['accuracy_low']:.2f}–{values['accuracy_high']:.2f}"

        second = data["version_2"]["metrics"]
        labels = second["confusion_matrix"]["labels"]
        parts += [
            f"## {title} ({second['rows']} rows)",
            _table(
                ["Measure", *versions.values()],
                [
                    [label, *(show(item["metrics"][key]) for item in both)]
                    for label, key in scores
                ] + [["Accuracy, 95% range", *(span(item["metrics"]) for item in both)]],
            ),
            f"On these identical rows, both models were right on "
            f"{comparison['both_correct']}, only version 1 on "
            f"{comparison['only_first_correct']}, only version 2 on "
            f"{comparison['only_second_correct']} and neither on "
            f"{comparison['both_wrong']}. Accuracy changed by "
            f"{100 * comparison['accuracy_difference']:+.1f} points (95% range "
            f"{100 * comparison['difference_low']:+.1f} to "
            f"{100 * comparison['difference_high']:+.1f}).",
            "### Version 2 model: confusion matrix and classes",
            _table(
                ["Actual", *(f"Predicted {label}" for label in labels)],
                [
                    [label, *counts]
                    for label, counts in zip(labels, second["confusion_matrix"]["counts"])
                ],
            ),
            _table(
                ["Class", "Precision", "Recall", "F1", "Rows"],
                [
                    [label, f"{c['precision']:.3f}", f"{c['recall']:.3f}",
                     f"{c['f1-score']:.3f}", int(c["support"])]
                    for label, c in second["per_class"].items()
                ],
            ),
            "### By language",
            _table(
                ["Language", "Version 1 accuracy", "Version 2 accuracy (95% range)",
                 "Version 2 macro F1", "Version 2 false positives",
                 "Version 2 false negatives"],
                [
                    [language, f"{data['version_1']['languages'][language]['accuracy']:.2f}",
                     f"{m['accuracy']:.2f} ({span(m)})", f"{m['macro_f1']:.2f}",
                     m["false_positives"], m["false_negatives"]]
                    for language, m in data["version_2"]["languages"].items()
                ],
            ),
            "### By negation and category",
            _table(
                ["Group", *(f"{label}: correct" for label in versions.values())],
                [
                    [group.removeprefix("category: "),
                     *(ratio(item["subgroups"][group]) for item in both)]
                    for group in data["version_2"]["subgroups"]
                ],
            ),
            "### Contrast pairs",
            _table(
                ["Model", "Pairs", "Both right", "Same label for both"],
                [
                    [label, pairs["pairs"], pairs["both_correct"],
                     pairs["same_label_for_both"]]
                    for version, label in versions.items()
                    for pairs in [data[version]["contrast_pairs"]]
                ],
            ),
            "### Reliance on shortcut words",
            "How much the words push towards distress (+) or away from it (-), measured "
            "by removing them. The models use very different probability ranges, so the "
            "change is given relative to the spread (standard deviation) of each "
            "model's own probabilities, with points in brackets.",
            _table(
                ["Words", "Sentences", *versions.values()],
                [
                    [group.capitalize(), values["rows_with_word"],
                     *(f"{w['relative_change']:+.2f} ({100 * w['mean_change']:+.1f})"
                       for item in both for w in [item["word_removal"][group]])]
                    for group, values in data["version_2"]["word_removal"].items()
                ],
            ),
        ]
        words = [
            item for item in data["analysis"]["version_2"]["words"]
            if item["validation_rows"] >= MIN_WORD_ROWS
        ]
        words.sort(key=lambda item: (-abs(item["mean_effect"]), item["word"]))
        parts += [
            f"Strongest words for version 2, among those in at least {MIN_WORD_ROWS} "
            "sentences. Training counts are distress / no distress.",
            _table(
                ["Word", "Language", "Effect", "Sentences", "Training"],
                [
                    [w["word"], w["language"], f"{100 * w['mean_effect']:+.1f}",
                     w["validation_rows"],
                     f"{w['train_distress_rows']} / {w['train_other_rows']}"]
                    for w in words[:15]
                ],
            ),
            f"Every version 2 prediction is in `{name}/predictions.csv`.",
        ]
        records = data["analysis"]["version_2"]["records"]
        for category, heading in (
            (FALSE_POSITIVE, "False positives"), (FALSE_NEGATIVE, "False negatives")
        ):
            errors = [record for record in records if record["category"] == category]
            parts += [
                f"### Version 2 {heading.lower()} ({len(errors)})",
                _table(
                    ["Scenario", "Language", "Synthetic sentence",
                     "Distress probability", "Words that pushed most towards the error"],
                    [
                        [r["scenario_id"], r["language"], r["text"],
                         f"{r['distress_probability']:.2f}",
                         ", ".join(r["strongest_words"])]
                        for r in errors
                    ],
                ),
            ]
    return "\n\n".join(parts) + "\n"


def write_reports(result: dict, directory: Path = REPORT_DIR) -> list[Path]:
    paths = []
    for name, data in result.items():
        paths += write_csv_reports(data["analysis"]["version_2"], directory / name)

    def rounded(value):
        if isinstance(value, dict):
            return {key: rounded(item) for key, item in value.items()}
        return round(value, 4) if isinstance(value, float) else value

    scores = {
        name: {key: value for key, value in data.items() if key != "analysis"}
        for name, data in result.items()
    }
    summary = directory / "summary.md"
    summary.write_text(write_summary(result), encoding="utf-8", newline="\n")
    path = directory / "metrics.json"
    path.write_text(
        json.dumps({"data": "synthetic", **rounded(scores)}, indent=2,
                   ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    return [*paths, summary, path]


def main() -> None:
    model_1, model_2 = load_model(), load_model(model_path())
    for model, manifest in (
        (model_1, load_manifest()), (model_2, load_manifest(SPLITS_DIR))
    ):
        if model.metadata["dataset_fingerprint"] != manifest["dataset_fingerprint"]:
            raise DatasetError(
                f"{model.metadata['model_name']} was trained on different data"
            )
    result = evaluate(
        model_1, model_2,
        {VALIDATION: load_split("validation", SPLITS_DIR),
         TEST: load_split("test", TEST_DIR)},
        load_split("train"), load_split("train", SPLITS_DIR),
    )
    paths = write_reports(result)
    for name, data in result.items():
        print(f"{name} (synthetic)")
        for version in ("version_1", "version_2"):
            scores = data[version]["metrics"]
            print(
                f"  {version}  accuracy {scores['accuracy']:.4f}  "
                f"macro F1 {scores['macro_f1']:.4f}"
            )
    print(f"Saved {len(paths)} files in {REPORT_DIR.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
