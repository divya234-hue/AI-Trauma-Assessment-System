"""Decide whether a matched phrase is probably negated in its own clause."""

from collections.abc import Sequence
from typing import Literal

from ai_engine.nlp.spelling import canonical_token
from ai_engine.nlp.text_preprocessing import NEGATIONS, TokenSpan


PhraseLanguage = Literal["english", "hindi"]

# NEGATIONS is also used by the ML datasets, whose saved statistics depend on
# it, so the extra words live here.
_NEGATIONS = frozenset(
    canonical_token(word)
    for word in NEGATIONS
    | {"without", "nor", "neither", "ain't", "hadn't", "shouldn't", "bina", "बिना", "ना"}
)
# In mixed sentences these follow English words too: "main safe nahi hoon".
_HINDI_NEGATIONS = frozenset(
    canonical_token(word) for word in ("nahi", "mat", "नहीं", "मत", "न")
)
_CONJUNCTIONS = frozenset(
    "but because although though however since while when if "
    "lekin magar kyunki kyonki jabki agar लेकिन मगर क्योंकि जबकि अगर".split()
)
_WORDS_BEFORE = 4
_WORDS_AFTER = 3


def is_negation(token: str) -> bool:
    return canonical_token(token) in _NEGATIONS


def _reverses_meaning(words: Sequence[str], position: int) -> bool:
    """False for negations that strengthen a statement instead of denying it."""
    following = words[position + 1 : position + 2]
    if following and following[0] in {"only", "just", "stop", "help", "doubt"}:
        return False  # "not only scared", "can't stop feeling afraid"
    if words[position] == "never":
        # "I have never been so afraid"
        return not {"so", "this", "more"}.intersection(words[position + 1 :])
    return True


def is_negated(
    spans: Sequence[TokenSpan], start: int, end: int, language: PhraseLanguage
) -> bool:
    """Check the words around spans[start:end], inside the same clause only.

    English puts the negation before ("not afraid"). Hindi puts it after
    ("डर नहीं लगता") or directly before ("nahi darr lagta").
    """
    tokens = [canonical_token(span.token) for span in spans]

    def same_clause(index: int, neighbour: int) -> bool:
        return (
            spans[index].clause == spans[neighbour].clause
            and tokens[index] not in _CONJUNCTIONS
        )

    first = start
    limit = _WORDS_BEFORE if language == "english" else 1
    while first > 0 and start - first < limit and same_clause(first - 1, start):
        first -= 1
    before = tokens[first:start]
    if any(
        word in _NEGATIONS and _reverses_meaning(before, position)
        for position, word in enumerate(before)
    ):
        return True
    last = end
    while (
        last < len(tokens)
        and last - end < _WORDS_AFTER
        and same_clause(last, end - 1)
    ):
        last += 1
    negations = _HINDI_NEGATIONS if language == "english" else _NEGATIONS
    return any(word in negations for word in tokens[end:last])
