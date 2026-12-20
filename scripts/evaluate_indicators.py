"""Measure the rules against the project's synthetic annotations.

The phrases were written alongside the 12 sample cases and the challenge cases,
so both results are regression checks, not accuracy on unseen text. The ML
training and validation sentences were not written for these rules; they show
how often the rules find anything at all. No test set is read.
"""

import csv
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.assessment.explanation import (  # noqa: E402
    ENGINE_NAME,
    ENGINE_VERSION,
    analyze_text,
)
from ai_engine.nlp.indicator_detection import (  # noqa: E402
    INDICATOR_PATTERNS,
    detect_indicators,
)


def evaluate(cases: list[dict]) -> dict:
    counts = {name: {"tp": 0, "fp": 0, "fn": 0} for name in INDICATOR_PATTERNS}
    language_correct = 0
    for case in cases:
        analysis = analyze_text(case["text"])
        language_correct += analysis["language"]["language"] == case["language"]
        expected = set(case["example_indicators"])
        detected = set(analysis["indicators"])
        for name, count in counts.items():
            count["tp"] += name in expected and name in detected
            count["fp"] += name not in expected and name in detected
            count["fn"] += name in expected and name not in detected
    return {
        "cases": len(cases),
        "language_correct": language_correct,
        "indicators": counts,
    }


def evaluate_challenge() -> tuple[int, int]:
    """Count challenge cases whose indicators are exactly the expected ones."""
    path = PROJECT_ROOT / "data" / "synthetic" / "indicator_challenge_cases.json"
    cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
    correct = sum(
        set(detect_indicators(case["text"])) == set(case["evidence"])
        for case in cases
    )
    return correct, len(cases)


def measure_coverage() -> dict[str, tuple[int, int]]:
    """Per ML label: sentences with at least one indicator, and all sentences."""
    counts: dict[str, tuple[int, int]] = {}
    for split in ("train", "validation"):
        path = PROJECT_ROOT / "ml" / "data" / "splits_v2" / f"{split}.csv"
        with path.open(encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file):
                found, total = counts.get(row["label"], (0, 0))
                found += bool(detect_indicators(row["text"]))
                counts[row["label"]] = (found, total + 1)
    return counts


def main() -> None:
    path = PROJECT_ROOT / "data" / "synthetic" / "sample_cases.json"
    result = evaluate(json.loads(path.read_text(encoding="utf-8"))["cases"])
    print(f"{ENGINE_NAME} {ENGINE_VERSION} on {result['cases']} synthetic cases")
    print("Regression check on the development examples, NOT model accuracy.\n")
    print(f"{'indicator':<16}{'TP':>4}{'FP':>4}{'FN':>4}")
    for name, count in result["indicators"].items():
        print(f"{name:<16}{count['tp']:>4}{count['fp']:>4}{count['fn']:>4}")
    print(f"\nLanguage identified: {result['language_correct']}/{result['cases']}")
    correct, total = evaluate_challenge()
    print(f"Challenge cases (spelling, negation, context): {correct}/{total}")
    print("\nML training and validation sentences with at least one indicator:")
    for label, (found, total) in sorted(measure_coverage().items()):
        print(f"  {label:<24}{found:>4} of {total}  ({found / total:.0%})")


if __name__ == "__main__":
    main()
