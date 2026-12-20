"""Unicode-aware text cleanup and tokenization for synthetic examples."""

import unicodedata
from typing import NamedTuple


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


_APOSTROPHES = frozenset("'\u2018\u2019\u02bc\u00b4`")
# Invisible joiners that some Hindi keyboards put inside a word.
_JOINERS = frozenset("\u200c\u200d")


class TokenSpan(NamedTuple):
    """A normalized token, its place in the original text and its clause."""

    token: str
    start: int
    end: int
    clause: int


def _is_word_character(character: str) -> bool:
    return unicodedata.category(character)[0] in {"L", "M", "N"}


def tokenize_with_spans(text: str) -> list[TokenSpan]:
    """Tokenize like `tokenize_text`, keeping positions and clause numbers.

    Punctuation starts a new clause, so "I can't go, I am scared" does not put
    "can't" next to "scared".
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    spans: list[TokenSpan] = []
    start: int | None = None
    clause = 0
    for index in range(len(text) + 1):
        character = text[index] if index < len(text) else ""
        following = text[index + 1] if index + 1 < len(text) else ""
        inside_word = bool(character) and (
            _is_word_character(character)
            or (
                character in _APOSTROPHES | _JOINERS
                and start is not None
                and bool(following)
                and _is_word_character(following)
            )
        )
        if inside_word:
            start = index if start is None else start
            continue
        if start is not None:
            word = "".join(
                "'" if c in _APOSTROPHES else c
                for c in text[start:index]
                if c not in _JOINERS
            )
            # Normalization can split one written word, such as a fraction.
            spans += [
                TokenSpan(token, start, index, clause) for token in tokenize_text(word)
            ]
            start = None
        if character and (
            character == "\n" or unicodedata.category(character)[0] == "P"
        ):
            clause += character != "-"
    return spans
