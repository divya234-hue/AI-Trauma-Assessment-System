"""Validated access to the project's fictional sample cases."""

import json
from functools import lru_cache
from typing import TypedDict

from backend.app.config import SYNTHETIC_CASES_PATH


class SyntheticCase(TypedDict):
    case_id: str
    language: str
    text: str
    synthetic: bool


@lru_cache(maxsize=1)
def get_synthetic_cases() -> dict[str, SyntheticCase]:
    if not SYNTHETIC_CASES_PATH.is_file():
        raise FileNotFoundError(
            f"Synthetic case dataset not found: {SYNTHETIC_CASES_PATH}"
        )

    dataset = json.loads(SYNTHETIC_CASES_PATH.read_text(encoding="utf-8"))
    if not isinstance(dataset, dict) or not isinstance(
        dataset.get("cases"), list
    ):
        raise ValueError("Synthetic case dataset has an invalid structure")

    cases: dict[str, SyntheticCase] = {}
    for entry in dataset["cases"]:
        if not isinstance(entry, dict):
            raise ValueError("Synthetic case entry must be an object")

        case_id = entry.get("case_id")
        language = entry.get("language")
        text = entry.get("text")
        if (
            not isinstance(case_id, str)
            or not case_id
            or not isinstance(language, str)
            or not isinstance(text, str)
            or entry.get("synthetic") is not True
        ):
            raise ValueError(
                "Each dataset case must have an ID, language, text, "
                "and synthetic=true"
            )
        if case_id in cases:
            raise ValueError(f"Duplicate synthetic case ID: {case_id}")

        cases[case_id] = {
            "case_id": case_id,
            "language": language,
            "text": text,
            "synthetic": True,
        }

    return cases
