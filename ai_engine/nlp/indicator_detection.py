"""Transparent keyword indicators for fictional or synthetic text only."""

from ai_engine.nlp.text_preprocessing import tokenize_text


INDICATOR_PATTERNS: dict[str, tuple[str, ...]] = {
    "fear": (
        "afraid",
        "scared",
        "frightened",
        "डर",
        "डर लगता",
        "भय",
        "darr",
        "dar",
        "darr lagta",
        "dar lagta",
    ),
    "distress": (
        "distressed",
        "upset",
        "overwhelmed",
        "परेशान",
        "बेचैन",
        "pareshan",
        "bechain",
    ),
    "threat": (
        "threat",
        "threatened",
        "following",
        "keeps following",
        "धमकी",
        "पीछा",
        "dhamki",
        "peecha",
    ),
    "isolation": (
        "alone",
        "lonely",
        "no one",
        "nobody",
        "don't have anyone",
        "do not have anyone",
        "have no one",
        "no one nearby",
        "कोई नहीं",
        "कोई नहीं है",
        "कोई ऐसा नहीं",
        "मेरे पास कोई नहीं",
        "koi nahi",
        "koi nahin",
        "mere paas koi nahi",
        "akela",
        "akeli",
    ),
    "helplessness": (
        "helpless",
        "powerless",
        "hard to explain",
        "finding it hard",
        "can't explain",
        "cannot explain",
        "don't know what to do",
        "बता पाना मुश्किल",
        "मुश्किल लग रहा",
        "बेबस",
        "mushkil lag raha",
        "samajh nahi aa raha",
        "bebas",
    ),
    "urgent_request": (
        "please help",
        "need help",
        "need assistance",
        "help me",
        "कृपया मुझे",
        "मदद चाहिए",
        "सहायता चाहिए",
        "मदद कीजिए",
        "please mujhe",
        "help chahiye",
        "madad chahiye",
        "madad kijiye",
    ),
}


def detect_indicators(text: str) -> dict[str, list[str]]:
    """Return matched indicator names and keyword evidence.

    Matches are experimental text cues only. They do not prove a condition,
    establish what happened, or determine anyone's safety.
    """
    tokens = tokenize_text(text)
    findings: dict[str, list[str]] = {}

    for indicator, phrases in INDICATOR_PATTERNS.items():
        evidence: list[str] = []
        patterns = [tokenize_text(phrase) for phrase in phrases]
        start = 0

        while start < len(tokens):
            matching_patterns = [
                pattern
                for pattern in patterns
                if tokens[start : start + len(pattern)] == pattern
            ]
            if matching_patterns:
                longest_match = max(matching_patterns, key=len)
                evidence.append(" ".join(tokens[start : start + len(longest_match)]))
                start += len(longest_match)
            else:
                start += 1

        if evidence:
            findings[indicator] = evidence

    return findings
