"""Measure the rules against the project's synthetic annotations.

The phrases were written alongside the 12 sample cases and the challenge cases,
so both results are regression checks, not accuracy on unseen text.

The holdout cases were frozen before the rules of engine 3.0.0 were written and
must never be used to tune them; they give the only precision and recall here.
The ML training and validation sentences were not written for these rules; they
show how often the rules find anything at all. No ML test set is read.

    python scripts/evaluate_indicators.py            # print everything
    python scripts/evaluate_indicators.py --record   # also save holdout scores
"""

import csv
import hashlib
import json
import sys
from datetime import UTC, datetime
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


HOLDOUT_PATH = PROJECT_ROOT / "data" / "synthetic" / "indicator_holdout_cases.json"
SCORES_PATH = PROJECT_ROOT / "data" / "synthetic" / "indicator_holdout_scores.json"


def _ratio(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 3) if denominator else None


def _scores(counts: dict[str, int]) -> dict:
    return {
        **counts,
        "precision": _ratio(counts["tp"], counts["tp"] + counts["fp"]),
        "recall": _ratio(counts["tp"], counts["tp"] + counts["fn"]),
    }


def evaluate_holdout() -> dict:
    """Precision and recall on the frozen holdout cases, sentence by sentence.

    An indicator counts as found when at least one match is evidence. Matches
    that the rules set aside are not counts, but stay visible in the app.
    """
    document = json.loads(HOLDOUT_PATH.read_text(encoding="utf-8"))
    cases = document["cases"]
    names = list(dict.fromkeys(
        [*INDICATOR_PATTERNS, *(n for case in cases for n in case["expected"])]
    ))
    empty = lambda: {"tp": 0, "fp": 0, "fn": 0}  # noqa: E731
    by_indicator = {name: empty() for name in names}
    by_language: dict[str, dict[str, int]] = {}
    exact = {"all": 0, "with_indicator": 0, "without_indicator": 0}
    sizes = {"all": 0, "with_indicator": 0, "without_indicator": 0}
    errors = []
    for case in cases:
        expected, found = set(case["expected"]), set(detect_indicators(case["text"]))
        language = by_language.setdefault(case["language"], empty())
        for name in names:
            key = (
                "tp" if name in expected and name in found
                else "fp" if name in found
                else "fn" if name in expected
                else None
            )
            if key:
                by_indicator[name][key] += 1
                language[key] += 1
        group = "with_indicator" if expected else "without_indicator"
        for bucket in ("all", group):
            sizes[bucket] += 1
            exact[bucket] += expected == found
        if expected != found:
            errors.append({
                "case_id": case["case_id"],
                "missed": sorted(expected - found),
                "extra": sorted(found - expected),
            })
    total = {key: sum(c[key] for c in by_indicator.values()) for key in ("tp", "fp", "fn")}
    return {
        "engine": f"{ENGINE_NAME} {ENGINE_VERSION}",
        "holdout_sha256": hashlib.sha256(HOLDOUT_PATH.read_bytes()).hexdigest(),
        "cases": len(cases),
        "overall": _scores(total),
        "by_indicator": {name: _scores(c) for name, c in by_indicator.items()},
        "by_language": {name: _scores(c) for name, c in by_language.items()},
        "exact_match": {key: f"{exact[key]} of {sizes[key]}" for key in exact},
        "errors": errors,
    }


def record_holdout(result: dict) -> None:
    """Keep one entry per engine version. An existing entry is never replaced."""
    saved = (
        json.loads(SCORES_PATH.read_text(encoding="utf-8"))
        if SCORES_PATH.exists()
        else {"note": "Scores on indicator_holdout_cases.json. Append only.", "runs": []}
    )
    if any(run["engine"] == result["engine"] for run in saved["runs"]):
        print(f"\nScores for {result['engine']} are already recorded; nothing changed.")
        return
    saved["runs"].append({"recorded_at": datetime.now(UTC).isoformat(timespec="seconds"), **result})
    SCORES_PATH.write_text(
        json.dumps(saved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"\nSaved holdout scores for {result['engine']}.")


def _show(value: float | None) -> str:
    return "  n/a" if value is None else f"{value:5.2f}"


def print_holdout(result: dict) -> None:
    print(f"\nHoldout: {result['cases']} synthetic sentences, frozen before the 3.0.0 rules")
    print(f"{'':<22}{'TP':>4}{'FP':>4}{'FN':>4}  precision  recall")
    rows = [*result["by_indicator"].items(), ("", None), *result["by_language"].items(),
            ("all", result["overall"])]
    for name, s in rows:
        if s is None:
            continue
        print(f"{name:<22}{s['tp']:>4}{s['fp']:>4}{s['fn']:>4}    {_show(s['precision'])}  {_show(s['recall'])}")
    exact = result["exact_match"]
    print(f"Exactly right: {exact['all']} sentences "
          f"({exact['with_indicator']} with an indicator, "
          f"{exact['without_indicator']} without one)")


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
    print(f"{'indicator':<22}{'TP':>4}{'FP':>4}{'FN':>4}")
    for name, count in result["indicators"].items():
        print(f"{name:<22}{count['tp']:>4}{count['fp']:>4}{count['fn']:>4}")
    print(f"\nLanguage identified: {result['language_correct']}/{result['cases']}")
    correct, total = evaluate_challenge()
    print(f"Challenge cases (spelling, negation, context): {correct}/{total}")
    holdout = evaluate_holdout()
    print_holdout(holdout)
    print("\nML training and validation sentences with at least one indicator:")
    for label, (found, total) in sorted(measure_coverage().items()):
        print(f"  {label:<24}{found:>4} of {total}  ({found / total:.0%})")
    if "--record" in sys.argv:
        record_holdout(holdout)


if __name__ == "__main__":
    main()
