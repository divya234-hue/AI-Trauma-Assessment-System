"""Text cleaning shared by dataset loading, training and inference."""

import unicodedata


# Characters typed in place of the apostrophe in words like "don't".
APOSTROPHES = str.maketrans(dict.fromkeys("\u2018\u2019\u02bc\u00b4`", "'"))
ZERO_WIDTH_SPACE = "\u200b"


def clean_text(text: str) -> str:
    """Normalize Unicode, drop invisible characters and tidy whitespace.

    No word is ever removed, so negations such as "not", "नहीं" and "nahi" stay.
    Case and punctuation stay too, because they carry meaning.
    """
    # Apostrophes come first: NFKC would turn "don´t" into two words.
    normalized = unicodedata.normalize("NFKC", text.translate(APOSTROPHES))
    characters = []
    for character in normalized:
        category = unicodedata.category(character)
        if character == ZERO_WIDTH_SPACE or category == "Cc":
            # These separate words; deleting them would turn "not safe" into
            # "notsafe".
            characters.append(" ")
        elif category != "Cf":
            characters.append(character)
    return " ".join("".join(characters).split())


def clean_texts(texts: list[str]) -> list[str]:
    return [clean_text(text) for text in texts]
