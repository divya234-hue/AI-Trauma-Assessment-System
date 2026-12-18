"""Rule-based English/Hindi/Hinglish identification; not a trained model."""

from typing import Literal, TypedDict

from ai_engine.nlp.text_preprocessing import tokenize_text


DetectedLanguage = Literal["English", "Hindi", "Hinglish", "Undetermined"]


class LanguageDetection(TypedDict):
    language: DetectedLanguage
    method: Literal["script_and_function_word_rules"]
    devanagari_tokens: int
    romanized_hindi_tokens: int
    total_tokens: int


# Common romanized Hindi words. Words that are also ordinary English
# ("main", "to", "the", "is", "are") are deliberately left out.
_ROMANIZED_HINDI = frozenset(
    """
    mujhe mujhko mera meri mere hum humein hamara aap aapka tum tumhara uska
    uski unka hai hain hoon hun tha thi nahi nahin nhi kya kyun kyon kaise kab
    kahan yahan wahan koi kisi kuch kuchh aur lekin agar toh bhi ke ka ki ko
    mein paas saath bahut bohot jab tab jisse karta karti karte karna karne
    raha rahi rahe lagta lagti lag gaya gayi hua hui baat ghar darr madad
    chahiye sakta sakti sakun apna apni
    """.split()
)
_MIN_ROMANIZED_TOKENS = 2
_MIN_ROMANIZED_SHARE = 0.15


def _is_devanagari(token: str) -> bool:
    return any("\u0900" <= character <= "\u097f" for character in token)


def detect_language(text: str) -> LanguageDetection:
    """Classify by script first, then by romanized Hindi function words."""
    tokens = [token for token in tokenize_text(text) if not token.isnumeric()]
    devanagari = sum(_is_devanagari(token) for token in tokens)
    romanized = sum(token in _ROMANIZED_HINDI for token in tokens)
    latin = sum(token[0].isascii() for token in tokens)

    language: DetectedLanguage
    if devanagari and devanagari >= latin:
        language = "Hindi"
    elif devanagari or (
        romanized >= _MIN_ROMANIZED_TOKENS
        and romanized / len(tokens) >= _MIN_ROMANIZED_SHARE
    ):
        language = "Hinglish"
    elif latin >= 2 and latin == len(tokens):
        language = "English"
    else:
        language = "Undetermined"

    return {
        "language": language,
        "method": "script_and_function_word_rules",
        "devanagari_tokens": devanagari,
        "romanized_hindi_tokens": romanized,
        "total_tokens": len(tokens),
    }
