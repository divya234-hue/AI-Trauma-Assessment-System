"""Unicode-aware text cleanup and tokenization for synthetic examples."""

import unicodedata


def normalize_text(text: str) -> str:
    """Normalize Unicode, lowercase text, and collapse repeated whitespace."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    normalized = unicodedata.normalize("NFKC", text).casefold()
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

        if character in {"'", "’"} and current_token and index + 1 < len(normalized):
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
