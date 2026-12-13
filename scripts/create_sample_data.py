"""Create a small, fictional dataset for local academic development and tests."""

import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = PROJECT_ROOT / "data" / "synthetic" / "sample_cases.json"

SAMPLE_CASES = [
    {
        "case_id": "SYN-EN-001",
        "language": "English",
        "text": "I feel afraid when someone keeps following me on my way home.",
        "example_indicators": ["fear", "threat"],
    },
    {
        "case_id": "SYN-EN-002",
        "language": "English",
        "text": "I feel very upset and I am finding it hard to explain what happened.",
        "example_indicators": ["distress", "helplessness"],
    },
    {
        "case_id": "SYN-EN-003",
        "language": "English",
        "text": "I do not have anyone nearby I can ask for support.",
        "example_indicators": ["isolation"],
    },
    {
        "case_id": "SYN-EN-004",
        "language": "English",
        "text": "Please help me find a way to speak with a support professional.",
        "example_indicators": ["urgent_request"],
    },
    {
        "case_id": "SYN-HI-001",
        "language": "Hindi",
        "text": "जब कोई घर जाते समय मेरा पीछा करता है, तो मुझे डर लगता है।",
        "example_indicators": ["fear", "threat"],
    },
    {
        "case_id": "SYN-HI-002",
        "language": "Hindi",
        "text": "मैं बहुत परेशान हूँ और जो हुआ उसे बता पाना मुश्किल लग रहा है।",
        "example_indicators": ["distress", "helplessness"],
    },
    {
        "case_id": "SYN-HI-003",
        "language": "Hindi",
        "text": "यहाँ मेरे पास कोई ऐसा नहीं है जिससे मैं मदद माँग सकूँ।",
        "example_indicators": ["isolation"],
    },
    {
        "case_id": "SYN-HI-004",
        "language": "Hindi",
        "text": "कृपया मुझे किसी सहायता पेशेवर से बात करने का तरीका बताइए।",
        "example_indicators": ["urgent_request"],
    },
    {
        "case_id": "SYN-HI-EN-001",
        "language": "Hinglish",
        "text": "Jab koi ghar jaate waqt mera peecha karta hai, mujhe darr lagta hai.",
        "example_indicators": ["fear", "threat"],
    },
    {
        "case_id": "SYN-HI-EN-002",
        "language": "Hinglish",
        "text": "Main bahut pareshan hoon aur jo hua use explain karna mushkil lag raha hai.",
        "example_indicators": ["distress", "helplessness"],
    },
    {
        "case_id": "SYN-HI-EN-003",
        "language": "Hinglish",
        "text": "Yahan mere paas koi nahi hai jisse main support maang sakun.",
        "example_indicators": ["isolation"],
    },
    {
        "case_id": "SYN-HI-EN-004",
        "language": "Hinglish",
        "text": "Please mujhe kisi support professional se baat karne ka tareeqa batayein.",
        "example_indicators": ["urgent_request"],
    },
]


def main() -> None:
    if OUTPUT_PATH.exists():
        raise FileExistsError(
            f"Refusing to overwrite existing synthetic dataset: {OUTPUT_PATH}"
        )

    dataset = {
        "dataset_label": "SYNTHETIC - fictional examples only",
        "purpose": "Local academic development and tests",
        "limitations": (
            "Example indicators are illustrative annotations, not expert "
            "ground truth, clinical labels, or validated evidence."
        ),
        "human_review_required": True,
        "cases": [
            {
                **case,
                "synthetic": True,
            }
            for case in SAMPLE_CASES
        ],
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(dataset, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Created {len(SAMPLE_CASES)} synthetic cases: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
