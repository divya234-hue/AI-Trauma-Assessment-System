"""Measure the rules against the dataset's illustrative annotations.

The keywords were written alongside this 12-case dataset, so the result is a
regression check, not an estimate of accuracy on unseen text.
"""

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
from ai_engine.nlp.indicator_detection import INDICATOR_PATTERNS  # noqa: E402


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


def main() -> None:
    path = PROJECT_ROOT / "data" / "synthetic" / "sample_cases.json"
    result = evaluate(json.loads(path.read_text(encoding="utf-8"))["cases"])
    print(f"{ENGINE_NAME} {ENGINE_VERSION} on {result['cases']} synthetic cases")
    print("Regression check on the development examples, NOT model accuracy.\n")
    print(f"{'indicator':<16}{'TP':>4}{'FP':>4}{'FN':>4}")
    for name, count in result["indicators"].items():
        print(f"{name:<16}{count['tp']:>4}{count['fp']:>4}{count['fn']:>4}")
    print(f"\nLanguage identified: {result['language_correct']}/{result['cases']}")


if __name__ == "__main__":
    main()
