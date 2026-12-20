"""Measure how far annotators agree, and list where they do not.

Kappa is agreement beyond what chance would give: 1 is full agreement, 0 is no
better than chance. It is None when it has no meaning, which is when there is
nothing to compare or when everybody used one single label.
"""

from collections import Counter
from itertools import combinations
from statistics import mean

from ml.utils.dataset_loader import Row


Votes = dict[str, dict[str, str]]  # sample_id -> annotator -> label


def cohen_kappa(first: list[str], second: list[str]) -> float | None:
    """Agreement of two annotators who labelled the same sentences in order."""
    if len(first) != len(second):
        raise ValueError("Both annotators need the same number of labels")
    if not first:
        return None
    total = len(first)
    observed = sum(a == b for a, b in zip(first, second)) / total
    one, two = Counter(first), Counter(second)
    expected = sum(one[label] * two[label] for label in one) / total**2
    return None if expected == 1 else (observed - expected) / (1 - expected)


def fleiss_kappa(items: list[list[str]]) -> float | None:
    """Agreement of several annotators. Each item is the labels of one sentence."""
    if not items:
        return None
    raters = len(items[0])
    if raters < 2 or any(len(labels) != raters for labels in items):
        raise ValueError("Every sentence needs the same number of labels, at least 2")
    counts = [Counter(labels) for labels in items]
    observed = mean(
        (sum(n * n for n in count.values()) - raters) / (raters * (raters - 1))
        for count in counts
    )
    totals = sum(counts, Counter())
    expected = sum((n / (len(items) * raters)) ** 2 for n in totals.values())
    return None if expected == 1 else (observed - expected) / (1 - expected)


def collect_votes(annotators: dict[str, list[Row]]) -> Votes:
    """Group labels by sentence. Rows without a label are left out."""
    votes: Votes = {}
    for annotator, rows in annotators.items():
        for row in rows:
            if row["label"]:
                votes.setdefault(row["sample_id"], {})[annotator] = row["label"]
    return votes


def measure_agreement(votes: Votes, names: list[str]) -> dict:
    """Use only the sentences that every named annotator labelled."""
    items = [
        [labels[name] for name in names]
        for labels in votes.values() if set(names) <= set(labels)
    ]
    kappa = None
    if len(names) == 2:
        kappa = cohen_kappa([a for a, _ in items], [b for _, b in items])
    elif len(names) > 2:
        kappa = fleiss_kappa(items)
    return {
        "method": "Cohen" if len(names) == 2 else "Fleiss",
        "sentences": len(items),
        "all_agree": sum(len(set(labels)) == 1 for labels in items),
        "kappa": kappa,
    }


def agreement(annotators: dict[str, list[Row]], languages: list[str]) -> dict:
    """Overall, per language and, for three or more annotators, per pair."""
    names = sorted(annotators)
    votes = collect_votes(annotators)
    language_of = {
        row["sample_id"]: row["language"] for rows in annotators.values() for row in rows
    }
    result = {"annotators": names, "groups": {}, "pairs": {}}
    if len(names) < 2:
        return result
    result["groups"]["All"] = measure_agreement(votes, names)
    for language in languages:
        chosen = {key: v for key, v in votes.items() if language_of[key] == language}
        result["groups"][language] = measure_agreement(chosen, names)
    if len(names) > 2:
        for pair in combinations(names, 2):
            result["pairs"][" and ".join(pair)] = measure_agreement(votes, list(pair))
    return result


def disagreements(annotators: dict[str, list[Row]]) -> list[dict]:
    """Sentences with different decisions on the label or on negation.

    Rejecting a sentence that somebody else labelled is also a disagreement.
    """
    found: dict[str, dict[str, Row]] = {}
    for annotator, rows in sorted(annotators.items()):
        for row in rows:
            if row["review_status"] in {"annotated", "rejected"}:
                found.setdefault(row["sample_id"], {})[annotator] = row
    result = []
    for sample_id, rows in sorted(found.items()):
        decisions = {name: row["label"] or "rejected" for name, row in rows.items()}
        fields = []
        if len(set(decisions.values())) > 1:
            fields.append("label")
        # A rejected row needs no negation value.
        negation = {r["negation_present"] for r in rows.values() if r["label"]}
        if len(negation) > 1:
            fields.append("negation_present")
        if fields:
            first = next(iter(rows.values()))
            result.append({
                "sample_id": sample_id,
                "language": first["language"],
                "scenario_category": first["scenario_category"],
                "differs_in": " and ".join(fields),
                "decisions": "; ".join(
                    f"{name}: {decision}" + (
                        f", negation {rows[name]['negation_present']}"
                        if decision != "rejected" else ""
                    )
                    for name, decision in decisions.items()
                ),
            })
    return result
