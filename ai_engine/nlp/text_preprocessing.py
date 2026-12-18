"""Unicode-aware text cleanup and tokenization for synthetic examples."""

import unicodedata


NEGATIONS = frozenset({
    "not", "never", "no", "don't", "doesn't", "didn't", "isn't", "aren't",
    "wasn't", "weren't", "can't", "cannot", "couldn't", "won't", "wouldn't",
    "haven't", "hasn't", "नहीं", "नही",
    "न", "मत", "nahi", "nahin", "mat",
})


def normalize_text(text: str) -> str:
    """Normalize Unicode and apostrophes, lowercase, and collapse whitespace."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    normalized = unicodedata.normalize("NFKC", text).casefold()
    # Phones and word processors type a curly apostrophe in words like "don’t".
    normalized = normalized.replace("’", "'")
    return " ".join(normalized.split())


def tokenize_text(text: str) -> list[str]:
    """Return Unicode word tokens while preserving combining marks and negation."""
    normalized = normalize_text(text)
    tokens: list[str] = []
    current_token: list[str] = []

    for index, character in enumerate(normalized):
        category = unicodedata.category(character)[0]
        if category in {"L", "M", "N"}:
            current_token.append(character)
            continue

        if character == "'" and current_token and index + 1 < len(normalized):
            next_category = unicodedata.category(normalized[index + 1])[0]
            if next_category in {"L", "M", "N"}:
                current_token.append(character)
                continue

        if current_token:
            tokens.append("".join(current_token))
            current_token = []

    if current_token:
        tokens.append("".join(current_token))

    return tokens
