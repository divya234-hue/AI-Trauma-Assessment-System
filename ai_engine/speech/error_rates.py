"""Word and character error rates for checking transcripts."""

import unicodedata
from collections.abc import Mapping, Sequence

from ai_engine.nlp.text_preprocessing import tokenize_text


_NUKTA = "\u093c"
_CHANDRABINDU, _ANUSVARA = "\u0901", "\u0902"


def normalize_for_scoring(text: str) -> list[str]:
    """Split into words, ignoring differences that are only spelling habits.

    Case and punctuation are dropped. For Hindi, the nukta dot and the choice
    between chandrabindu and anusvara are ignored, because both are written
    inconsistently. Every other spelling difference counts as an error.
    """
    plain = unicodedata.normalize("NFD", text).replace(_NUKTA, "")
    plain = plain.replace(_CHANDRABINDU, _ANUSVARA)
    return tokenize_text(unicodedata.normalize("NFC", plain))


def edit_distance(reference: Sequence, hypothesis: Sequence) -> int:
    """Fewest insertions, deletions and substitutions between two sequences."""
    previous = list(range(len(hypothesis) + 1))
    for row, expected in enumerate(reference, start=1):
        current = [row]
        for column, actual in enumerate(hypothesis, start=1):
            current.append(
                min(
                    previous[column] + 1,
                    current[column - 1] + 1,
                    previous[column - 1] + (expected != actual),
                )
            )
        previous = current
    return previous[-1]


def count_errors(
    reference: str,
    transcript: str,
    spellings: Mapping[str, str] | None = None,
) -> tuple[int, int, int, int]:
    """Return word errors, words, character errors and characters.

    `spellings` maps an English word to its Hindi spelling, because Hinglish
    may correctly be written with either.
    """

    def words(text: str) -> list[str]:
        replaced = [
            (spellings or {}).get(word, word) for word in tokenize_text(text)
        ]
        return normalize_for_scoring(" ".join(replaced))

    expected, heard = words(reference), words(transcript)
    if not expected:
        raise ValueError("A reference transcript must contain words")
    expected_text, heard_text = " ".join(expected), " ".join(heard)
    return (
        edit_distance(expected, heard),
        len(expected),
        edit_distance(expected_text, heard_text),
        len(expected_text),
    )
