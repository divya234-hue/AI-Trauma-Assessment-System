"""Transparent phrase rules for fictional or synthetic text only.

A match is a place where a listed phrase occurs. It becomes indicator evidence
only when the words around it neither negate it nor show an everyday meaning.
Other matches are kept and shown as set aside, so a reviewer can disagree.
"""

from functools import lru_cache
from typing import Literal, TypedDict

from ai_engine.nlp.negation import PhraseLanguage, is_negated
from ai_engine.nlp.spelling import canonical_token
from ai_engine.nlp.text_preprocessing import (
    TokenSpan,
    tokenize_text,
    tokenize_with_spans,
)


# "hindi" holds Devanagari and romanized phrases: both follow Hindi word order.
INDICATOR_PATTERNS: dict[str, dict[PhraseLanguage, tuple[str, ...]]] = {
    "fear": {
        "english": (
            "afraid", "scared", "frightened", "terrified", "fearful",
            "feel unsafe", "not safe", "don't feel safe", "do not feel safe",
            "doesn't feel safe", "never feel safe", "can't feel safe",
        ),
        "hindi": (
            "डर", "डर लगता", "डर लग रहा", "डर लगा", "डरा हुआ", "डरी हुई",
            "डरता", "डरती", "भय", "खौफ", "दहशत", "सुरक्षित नहीं",
            "darr", "darr lagta", "darr lag raha", "dara hua", "dari hui",
            "darta", "darti", "khauf", "surakshit nahi", "safe nahi",
            "safe feel nahi",
        ),
    },
    "distress": {
        "english": (
            "distressed", "upset", "overwhelmed", "can't cope", "cannot cope",
            "falling apart", "breaking down", "can't stop crying",
            "cannot stop crying",
        ),
        "hindi": (
            "परेशान", "बेचैन", "बेचैनी", "घबराहट", "घबराया हुआ", "घबराई हुई",
            "टूट गया", "टूट गई", "टूट रही", "टूट रहा",
            "pareshan", "bechain", "ghabrahat", "ghabraya hua", "ghabrayi hui",
            "toot gaya", "toot gayi", "toot rahi", "toot raha",
        ),
    },
    "threat": {
        "english": (
            "threat", "threats", "threatened", "following", "keeps following",
            "stalking me", "blackmailing me", "blackmailed",
            "going to hurt me", "will hurt me", "said he would hurt",
            "said they would hurt",
        ),
        "hindi": (
            "धमकी", "धमका", "धमकाया", "पीछा", "ब्लैकमेल",
            "मारने की धमकी", "dhamki", "dhamka", "peecha", "peecha karta",
            "blackmail kar", "maarne ki dhamki",
        ),
    },
    "isolation": {
        "english": (
            "alone", "lonely", "isolated", "no one", "nobody",
            "don't have anyone", "do not have anyone", "have no one",
            "no one nearby", "no one to talk to", "nobody to talk to",
            "cut off from",
        ),
        "hindi": (
            "कोई नहीं", "कोई नहीं है", "कोई ऐसा नहीं", "मेरे पास कोई नहीं",
            "अकेला", "अकेली", "अकेलापन",
            "koi nahi", "mere paas koi nahi", "akela", "akeli", "akelapan",
            "kisi se baat nahi",
        ),
    },
    "helplessness": {
        "english": (
            "helpless", "powerless", "hard to explain", "finding it hard",
            "can't explain", "cannot explain", "don't know what to do",
            "do not know what to do", "no way out", "feel trapped", "trapped",
            "nothing i can do",
        ),
        "hindi": (
            "बता पाना मुश्किल", "मुश्किल लग रहा", "बेबस", "लाचार", "असहाय",
            "समझ नहीं आ रहा", "कोई रास्ता नहीं",
            "mushkil lag raha", "samajh nahi aa raha", "bebas", "laachar",
            "koi raasta nahi", "kya karu samajh nahi",
        ),
    },
    "urgent_request": {
        "english": (
            "please help", "need help", "need assistance", "help me",
            "someone help", "send help",
        ),
        "hindi": (
            "कृपया मुझे", "मदद चाहिए", "सहायता चाहिए", "मदद कीजिए", "मदद करो",
            "मदद करें", "मदद की जरूरत", "बचा लो", "बचाओ",
            "please mujhe", "help chahiye", "madad chahiye", "madad kijiye",
            "madad karo", "madad karein", "madad ki zaroorat", "bacha lo",
            "help karo",
        ),
    },
}

# May stand between the words of a listed phrase: "darr bahut lagta hai".
_FILLERS = frozenset(
    canonical_token(word)
    for word in (
        "very so really too quite extremely just bahut bohot itna itni kaafi thoda "
        "bhi hi toh to sach बहुत इतना इतनी काफी थोड़ा भी ही तो"
    ).split()
)
_PEOPLE_AFTER = frozenset({"me", "us", "her", "him", "them", "my"})
_PEOPLE_BEFORE = frozenset(
    "keeps kept someone somebody man men he he's she they they're stranger "
    "strangers people guy guys car".split()
)
_SCHOOL_AND_HOBBY = frozenset(
    "homework assignment recipe cooking maths math project exam essay".split()
)

MatchStatus = Literal["evidence", "negated", "everyday_meaning"]


class IndicatorMatch(TypedDict):
    indicator: str
    # The tokens as written, and the listed phrase that they matched.
    phrase: str
    listed_phrase: str
    # text[start:end] is the exact evidence.
    start: int
    end: int
    status: MatchStatus
    note: str


class _Pattern(TypedDict):
    phrase: str
    words: list[str]
    language: PhraseLanguage


@lru_cache(maxsize=1)
def _compiled_patterns() -> dict[str, list[_Pattern]]:
    return {
        indicator: [
            {
                "phrase": phrase,
                "words": [canonical_token(token) for token in tokenize_text(phrase)],
                "language": language,
            }
            for language, phrases in languages.items()
            for phrase in phrases
        ]
        for indicator, languages in INDICATOR_PATTERNS.items()
    }


def _match_end(words: list[str], spans: list[TokenSpan], start: int, pattern) -> int:
    """Return the index after a match that begins at `start`, or 0 for none."""
    if words[start] != pattern[0]:
        return 0
    position = start + 1
    for expected in pattern[1:]:
        while (
            position < len(words)
            and words[position] != expected
            and words[position] in _FILLERS
        ):
            position += 1
        if (
            position >= len(words)
            or words[position] != expected
            or spans[position].clause != spans[start].clause
        ):
            return 0
        position += 1
    return position


def _everyday_meaning(words: list[str], start: int, end: int) -> str:
    """Explain why a match is probably an ordinary use, or return ""."""
    phrase = " ".join(words[start:end])
    before = words[max(0, start - 3) : start]
    after = words[end : end + 3]
    following = after[0] if after else ""

    if phrase == "following" and not (
        _PEOPLE_AFTER.intersection(after[:1]) or _PEOPLE_BEFORE.intersection(before)
    ):
        return '"Following" without a person usually means "next" or "obeying".'
    if phrase == "upset" and following in {"stomach", "tummy", "belly"}:
        return '"Upset stomach" describes an illness.'
    if phrase == "alone" and (before[-1:] == ["let"] or following == "time"):
        return '"Let alone" and "alone time" are everyday expressions.'
    if phrase == "afraid" and following in {"so", "not"}:
        return '"I\'m afraid so" is a polite expression.'
    if phrase == "darr" and {"byaj", "interest", "vikas"}.intersection(before):
        return '"Dar" also means "rate".'
    if words[start] in {"peecha", "पीछा"} and following.startswith(
        ("chhud", "chud", "छुड")
    ):
        return '"Peecha chhudana" means to get rid of something.'
    if words[start : start + 2] in (["help", "me"], ["need", "help"]) or (
        words[start:end] == ["please", "help"]
    ):
        if _SCHOOL_AND_HOBBY.intersection(words[end : end + 6]):
            return "The sentence asks for help with an everyday task."
    return ""


def find_indicator_matches(text: str) -> list[IndicatorMatch]:
    """Locate every listed phrase in the original text, in reading order."""
    spans = tokenize_with_spans(text)
    words = [canonical_token(span.token) for span in spans]
    matches: list[IndicatorMatch] = []

    for indicator, patterns in _compiled_patterns().items():
        start = 0
        while start < len(words):
            found = [
                (end, len(pattern["words"]), pattern)
                for pattern in patterns
                if (end := _match_end(words, spans, start, pattern["words"]))
            ]
            if not found:
                start += 1
                continue
            end, _, pattern = max(found, key=lambda item: item[:2])
            status: MatchStatus = "evidence"
            note = _everyday_meaning(words, start, end)
            if is_negated(spans, start, end, pattern["language"]):
                status = "negated"
                note = "A nearby negation probably reverses the meaning."
            elif note:
                status = "everyday_meaning"
            matches.append(
                {
                    "indicator": indicator,
                    "phrase": " ".join(span.token for span in spans[start:end]),
                    "listed_phrase": pattern["phrase"],
                    "start": spans[start].start,
                    "end": spans[end - 1].end,
                    "status": status,
                    "note": note,
                }
            )
            start = end

    return sorted(matches, key=lambda match: (match["start"], match["end"]))


def detect_indicators(text: str) -> dict[str, list[str]]:
    """Return indicator names with the phrases that count as evidence.

    Matches are experimental text cues only. They do not prove a condition,
    establish what happened, or determine anyone's safety. A missing indicator
    does not mean that distress is absent.
    """
    matches = find_indicator_matches(text)
    return {
        indicator: phrases
        for indicator in INDICATOR_PATTERNS
        if (
            phrases := [
                match["phrase"]
                for match in matches
                if match["indicator"] == indicator and match["status"] == "evidence"
            ]
        )
    }
