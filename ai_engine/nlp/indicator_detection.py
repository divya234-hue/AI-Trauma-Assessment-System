"""Transparent phrase rules for fictional or synthetic text only.

A match is a place where a listed phrase occurs. It becomes indicator evidence
only when the words around it neither negate it nor show an everyday meaning.
Other matches are kept and shown as set aside, so a reviewer can disagree.

Three kinds of rule exist:

- plain phrases, such as "end my life" or "जान से मार";
- phrases with a slot, such as "<f> kill <p>": "will kill me", "would kill my kids";
- verbs that count only when a person is on the receiving end. "Hits me" counts,
  "beat the traffic" is set aside. In Hindi the person comes first:
  "मुझे मारता", "maa ko maara", but not "ball ko maara".

Self-harm wording is matched only so that a person reads the text at once. The
lists contain no method words, and the match never becomes a score or a level.
"""

from functools import lru_cache
from typing import Literal, TypedDict

from ai_engine.nlp.negation import PhraseLanguage, is_negated
from ai_engine.nlp.spelling import canonical_token
from ai_engine.nlp.text_preprocessing import (
    NEGATIONS,
    TokenSpan,
    tokenize_text,
    tokenize_with_spans,
)


def _forms(stems: str, suffixes: str) -> tuple[str, ...]:
    """Spell out verb forms: _forms("मार", "ता ती") -> ("मारता", "मारती")."""
    return tuple(stem + suffix for stem in stems.split() for suffix in suffixes.split())


def _phrases(start: str, endings: str) -> tuple[str, ...]:
    """Complete one phrase in several ways: _phrases("मार", "रहा रही")."""
    return tuple(f"{start} {ending}" for ending in endings.split())


_HI_PAST_AND_HABIT = "ता ती ते ा ी े कर"
_ROMAN_PAST_AND_HABIT = "ta ti te a i e kar"
_HI_FUTURE = "ेगा ेगी ेंगे ूंगा ूंगी"
_ROMAN_FUTURE = "ega egi enge unga ungi oonga"


# "hindi" holds Devanagari and romanized phrases: both follow Hindi word order.
# Slots: <p> a person (me, her, my kids), <f> will or would, <t> my phone, my money.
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
            # Threats to kill or harm the person or their family.
            "death threat", "death threats", "threatened to kill",
            "threatens to kill", "threatened to hurt", "threatens to hurt",
            "threatened to take", "threatens to take",
            "<f> kill <p>", "<f> hurt <p>", "<f> harm <p>", "<f> hit <p>", "<f> beat <p>",
            "<f> burn <p>", "<f> kidnap <p>", "<f> take <p> away",
            "<f> take away <p>", "going to kill <p>", "going to hurt <p>",
            "going to harm <p>", "gonna kill <p>", "gonna hurt <p>",
        ),
        "hindi": (
            "धमकी", "धमका", "धमकाया", "पीछा", "ब्लैकमेल",
            "मारने की धमकी", "dhamki", "dhamka", "peecha", "peecha karta",
            "blackmail kar", "maarne ki dhamki",
            "जान से मार", "जान से मारने", "जान से मारेगा", "जान ले लेगा",
            "जान ले लेंगे", "मार देगा", "मार देगी", "मार देंगे", "मार डालेगा",
            "मार डालेगी", "मार डालेंगे", "मार दूंगा", "मार डालूंगा",
            "नुकसान पहुंचाएगा", "नुकसान पहुंचाएगी", "नुकसान पहुंचाएंगे",
            "नुकसान पहुंचा देगा", "नुकसान पहुंचा देंगे", "बदनाम कर देगा",
            "बदनाम कर देंगे",
            "jaan se maar", "jaan se maarne", "jaan se maarega", "jaan le lega",
            "jaan le lenge", "maar dega", "maar degi", "maar denge",
            "maar dalega", "maar daalega", "maar dalegi", "maar daalegi",
            "maar dalenge", "maar daalenge", "maar dunga", "maar doonga",
            "maar dalunga", "maar daalunga", "nuksaan pahunchayega",
            "nuksaan pahunchayegi", "nuksaan pahunchayenge",
            "nuksaan pahuncha dega", "nuksaan pahuncha denge",
            "badnaam kar dega", "badnaam kar denge",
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
    "physical_violence": {
        # Words that need no person: they rarely mean anything else.
        "english": ("beaten up", "assaulted", "raped", "molested"),
        "hindi": (
            "थप्पड", "मारपीट", "पिटाई", "घूंसा", "हाथ उठाता", "हाथ उठाया",
            "हाथ उठाती", "thappad", "maarpeet", "pitai", "ghoonsa",
            "haath uthata", "haath uthaya", "haath uthati",
        ),
    },
    "confinement_control": {
        "english": (
            "locked in", "locked up", "keeps me locked", "keep me locked",
            "keeps me inside", "keep me inside", "keeps me at home",
            "won't let me", "wouldn't let me", "doesn't let me", "does not let me",
            "didn't let me", "did not let me", "never lets me", "will not let me",
            "doesn't allow me", "does not allow me", "won't allow me",
            "will not allow me", "not allowed to go", "not allowed to leave",
            "not allowed to meet", "not allowed to talk", "not allowed to work",
            "not allowed to call", "not allowed out", "not allowed outside",
            "can't leave the house", "cannot leave the house", "can't leave home",
            "can't go out", "cannot go out",
            "took <t>", "takes <t>", "taken <t>", "took away <t>",
            "takes away <t>", "snatched <t>", "keeps <t>", "hides <t>", "hid <t>",
            "checks <t>", "reads <t>", "tracks <t>", "controls <t>",
        ),
        "hindi": (
            *_phrases("बाहर नहीं जाने", "देता देती देते"),
            *_phrases("जाने नहीं", "देता देती देते"),
            *_phrases("निकलने नहीं", "देता देती देते"),
            *_phrases("मिलने नहीं", "देता देती देते"),
            "घर से नहीं निकल सकती", "घर से नहीं निकल सकता",
            "बाहर नहीं जा सकती", "बाहर नहीं जा सकता", "कमरे में बंद",
            "घर में बंद", "फोन छीन", "फोन ले लिया", "मोबाइल छीन",
            "पासपोर्ट ले लिया", "पैसे छीन",
            *_phrases("jaane nahi", "deta deti dete"),
            *_phrases("nikalne nahi", "deta deti dete"),
            *_phrases("milne nahi", "deta deti dete"),
            "ghar se nahi nikal sakti", "ghar se nahi nikal sakta",
            "ghar se bahar nahi nikal sakti", "bahar nahi ja sakti",
            "bahar nahi ja sakta", "kamre mein band", "ghar mein band",
            "phone chheen", "phone le liya", "mobile chheen", "mobile le liya",
            "phone rakh liya", "paise chheen",
        ),
    },
    "self_harm_wording": {
        "english": (
            "kill myself", "killing myself", "end my life", "ending my life",
            "end my own life", "take my own life", "taking my own life",
            "end it all", "want to die", "wanna die", "wish i was dead",
            "wish i were dead", "better off dead", "rather be dead",
            "don't want to live", "do not want to live", "don't want to be alive",
            "no reason to live", "not worth living", "hurt myself",
            "hurting myself", "harm myself", "harming myself", "self harm",
            "suicide", "suicidal",
        ),
        "hindi": (
            "जीना नहीं चाहती", "जीना नहीं चाहता", "जीना नहीं है",
            "मर जाना चाहती", "मर जाना चाहता", "मरना चाहती", "मरना चाहता",
            "खुद को खत्म", "अपनी जान दे", "आत्महत्या", "खुदकुशी",
            "खुद को नुकसान", "खुद को मार",
            "jeena nahi chahti", "jeena nahi chahta", "jeena nahi hai",
            "mar jana chahti", "mar jana chahta", "marna chahti",
            "marna chahta", "khud ko khatam", "apni jaan de", "aatmahatya",
            "khudkushi", "khud ko nuksaan", "khud ko hurt", "khud ko maar",
        ),
    },
}

# Verbs that count only for a person: after the verb in English ("hits me"),
# before it in Hindi ("मुझे मारता", "maa ko maara").
Condition = Literal["person_after", "person_before"]
CONDITIONAL_PATTERNS: dict[str, list[tuple[PhraseLanguage, Condition, tuple[str, ...]]]] = {
    "physical_violence": [
        ("english", "person_after", (
            "hit", "hits", "hitting", "beat", "beats", "beating", "slap", "slaps",
            "slapped", "slapping", "punch", "punches", "punched", "punching",
            "kick", "kicks", "kicked", "kicking", "push", "pushes", "pushed",
            "pushing", "shove", "shoved", "choke", "chokes", "choked", "choking",
            "strangle", "strangled", "hurt", "hurts", "hurting", "attack",
            "attacks", "attacked", "burned", "burnt", "dragged",
        )),
        ("hindi", "person_before", (
            *_forms("मार पीट", _HI_PAST_AND_HABIT),
            *_phrases("मार", "रहा रही रहे"), *_phrases("पीट", "रहा रही रहे"),
            "लात", "धक्का",
            *_forms("maar peet", _ROMAN_PAST_AND_HABIT),
            *_phrases("maar", "raha rahi rahe"), *_phrases("peet", "raha rahi rahe"),
            "laat", "dhakka",
        )),
    ],
    "threat": [
        ("english", "person_after", ("kill", "kills", "killing", "murder")),
        ("hindi", "person_before", (
            *_forms("मार पीट", _HI_FUTURE), *_forms("maar peet", _ROMAN_FUTURE),
        )),
    ],
    "confinement_control": [
        ("english", "person_after", ("lock", "locks", "locked", "locking")),
    ],
}

# May stand between the words of a listed phrase: "darr bahut lagta hai".
_FILLERS = frozenset(
    canonical_token(word)
    for word in (
        "very so really too quite extremely just bahut bohot itna itni kaafi thoda "
        "bhi hi toh to sach roz har din kabhi बहुत इतना इतनी काफी थोड़ा भी ही तो "
        "रोज़ हर दिन कभी"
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

# Slot words. A possessive counts only with a family word or a belonging.
_OBJECT_PRONOUNS = frozenset("me us him her them".split())
_POSSESSIVES = frozenset("my our his her their".split())
_FAMILY = frozenset(
    "mother mom mum mummy father dad son sons daughter daughters kid kids child "
    "children baby family sister brother wife husband parents grandmother "
    "grandfather friend friends boyfriend girlfriend".split()
)
_BELONGINGS = frozenset(
    "phone mobile passport documents papers money salary wages earnings keys "
    "card cards id sim messages chats location".split()
)
# After a possessive these name a person too: "burned my hand".
_BODY_PARTS = frozenset(
    "hand hands arm arms face head leg legs back neck eye eyes ear ears nose "
    "mouth lip lips cheek cheeks stomach chest body skin hair finger fingers "
    "shoulder shoulders wrist wrists foot feet".split()
)
# Objects that make a violence verb clearly ordinary: "hit the gym",
# "beat the traffic", "locked my phone", "photo maari", "ball ko maara".
_EVERYDAY_OBJECTS = frozenset(
    canonical_token(word)
    for word in (
        "gym traffic road roads books sack hay bed button buttons snooze send "
        "brakes brake jackpot target deadline record records ground news shelves "
        "market time door doors car bike phone mobile laptop screen account "
        "computer toast food rice bread dinner lunch cake milk calories cart "
        "trolley file files mouse ball "
        "photo photos selfie gend chakkar machhar macchar makkhi goal chhakka "
        "chauka keel फोटो सेल्फी बॉल गेंद चक्कर मच्छर मक्खी गोल छक्का चौका कील"
    ).split()
)
_DETERMINERS = frozenset("the a an some that this those these".split())
_FUTURE = frozenset("will would shall gonna he'll she'll they'll i'll".split())
_DATIVE = frozenset(
    canonical_token(word)
    for word in (
        "mujhe mujhko humein use usko unhe unko tujhe tumhe "
        "मुझे मुझको हमें उसे उसको उन्हें उनको तुझे तुम्हें"
    ).split()
)
_PERSON_NOUNS = frozenset(
    canonical_token(word)
    for word in (
        "maa mummy papa beti beta bete bachche bachchon bachon bacho bachchi behen "
        "bhai biwi patni bahu ladki माँ मां मम्मी पापा बेटी बेटा बेटे बच्चे बच्चों "
        "बच्ची बहन भाई पत्नी बहू लड़की"
    ).split()
)
_GAMES = frozenset(
    "chess cards game games race match ludo carrom tennis football cricket "
    "record score".split()
)
_SUPPORT_WORDS = frozenset(
    "me my us cares care helps help listens listen understands believes loves "
    "visits calls talks talk to for with knows".split()
)
_HAVE_WORDS = frozenset("have has had got there there's i've".split())
_PLEASANT = frozenset(
    canonical_token(word)
    for word in (
        "nice enjoy enjoyed enjoying love loved like liked peaceful relaxing relaxed "
        "prefer pasand accha achha acha maza sukoon shanti अच्छा पसंद मज़ा सुकून शांति"
    ).split()
)
_ALONE_WORDS = frozenset(
    canonical_token(word) for word in "alone akela akeli अकेला अकेली".split()
)
_NEGATIONS = frozenset(canonical_token(word) for word in NEGATIONS)

MatchStatus = Literal["evidence", "negated", "everyday_meaning", "unclear"]

UNCLEAR_NOTE = (
    "No person is named as the one this happens to, so the meaning is unclear. "
    "Read the sentence to decide."
)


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
    condition: Condition | None


def _pattern_words(phrase: str) -> list[str]:
    words: list[str] = []
    for part in phrase.split():
        if part.startswith("<"):
            words.append(part)
        else:
            words += [canonical_token(token) for token in tokenize_text(part)]
    return words


@lru_cache(maxsize=1)
def _compiled_patterns() -> dict[str, list[_Pattern]]:
    compiled: dict[str, list[_Pattern]] = {
        indicator: [
            {
                "phrase": phrase,
                "words": _pattern_words(phrase),
                "language": language,
                "condition": None,
            }
            for language, phrases in languages.items()
            for phrase in phrases
        ]
        for indicator, languages in INDICATOR_PATTERNS.items()
    }
    for indicator, rules in CONDITIONAL_PATTERNS.items():
        compiled[indicator] += [
            {
                "phrase": phrase,
                "words": _pattern_words(phrase),
                "language": language,
                "condition": condition,
            }
            for language, condition, phrases in rules
            for phrase in phrases
        ]
    return compiled


def _fits(expected: str, words: list[str], position: int) -> int:
    """How many words at `position` fill `expected`; 0 if they do not."""
    if position >= len(words):
        return 0
    word = words[position]
    following = words[position + 1] if position + 1 < len(words) else ""
    if expected == "<f>":
        return int(word in _FUTURE)
    if expected == "<p>":
        if word in _POSSESSIVES and following in _FAMILY:
            return 2
        return int(word in _OBJECT_PRONOUNS)
    if expected == "<t>":
        return 2 if word in _POSSESSIVES and following in _BELONGINGS else 0
    return int(word == expected)


def _match_end(words: list[str], spans: list[TokenSpan], start: int, pattern) -> int:
    """Return the index after a match that begins at `start`, or 0 for none."""
    position = start
    for index, expected in enumerate(pattern):
        if index:
            while (
                position < len(words)
                and not _fits(expected, words, position)
                and words[position] in _FILLERS
            ):
                position += 1
        size = _fits(expected, words, position)
        if not size or any(
            spans[place].clause != spans[start].clause
            for place in range(position, position + size)
        ):
            return 0
        position += size
    return position


def _person_condition(
    words: list[str], spans: list[TokenSpan], start: int, end: int, condition: Condition
) -> str:
    """Explain why a verb does not happen to a person, or return ""."""
    if condition == "person_after":
        same_clause = end < len(words) and spans[end].clause == spans[start].clause
        following = words[end + 1] if end + 1 < len(words) else ""
        if same_clause and (
            _fits("<p>", words, end)
            or (words[end] in _POSSESSIVES and following in _BODY_PARTS)
        ):
            return ""
        return UNCLEAR_NOTE
    for place in range(max(0, start - 4), start):
        if spans[place].clause != spans[start].clause:
            continue
        if words[place] in _DATIVE or (
            words[place] in {"ko", "को"} and place and words[place - 1] in _PERSON_NOUNS
        ):
            return ""
    return UNCLEAR_NOTE


def _everyday_object(
    words: list[str], spans: list[TokenSpan], start: int, end: int, condition: Condition
) -> str:
    """Explain a clearly ordinary object of a violence verb, or return ""."""
    clause = spans[start].clause
    if condition == "person_after":
        place = end
        while (
            place < len(words)
            and spans[place].clause == clause
            and (words[place] in _DETERMINERS or words[place] in _POSSESSIVES)
        ):
            place += 1
        nearby = words[place : place + 1] if place < len(words) and spans[place].clause == clause else []
        example = '"hit the gym", "beat the traffic" or "locked my phone"'
    else:
        nearby = [
            words[place]
            for place in range(max(0, start - 3), start)
            if spans[place].clause == clause
        ]
        example = '"photo maari" or "ball ko maara"'
    if _EVERYDAY_OBJECTS.intersection(nearby):
        return f"The verb is used about a thing, as in {example}."
    return ""


def _threat_wording(words: list[str], spans: list[TokenSpan], start: int) -> bool:
    """True for "will hit me" or "wants to hit me": counted as a threat or intent."""
    return any(
        spans[place].clause == spans[start].clause
        and (words[place] in _FUTURE or words[place] == "to")
        for place in range(max(0, start - 2), start)
    )


def _sentence_words(words: list[str], spans: list[TokenSpan], text: str, index: int) -> list[str]:
    """The words of the sentence that holds word `index`."""
    breaks = ".!?।\n"

    def sentence_of(place: int) -> int:
        return sum(character in breaks for character in text[: spans[place].start])

    own = sentence_of(index)
    return [word for place, word in enumerate(words) if sentence_of(place) == own]


def _everyday_meaning(
    words: list[str], spans: list[TokenSpan], text: str, start: int, end: int
) -> str:
    """Explain why a match is probably an ordinary use, or return ""."""
    phrase = " ".join(words[start:end])
    before = words[max(0, start - 3) : start]
    after = words[end : end + 3]
    following = after[0] if after else ""
    rest_of_clause = [
        word
        for word, span in zip(words[end:], spans[end:])
        if span.clause == spans[start].clause
    ]

    if phrase == "following" and not (
        _PEOPLE_AFTER.intersection(after[:1]) or _PEOPLE_BEFORE.intersection(before)
    ):
        return '"Following" without a person usually means "next" or "obeying".'
    if phrase == "upset" and following in {"stomach", "tummy", "belly"}:
        return '"Upset stomach" describes an illness.'
    if phrase == "alone" and (before[-1:] == ["let"] or following == "time"):
        return '"Let alone" and "alone time" are everyday expressions.'
    if phrase in _ALONE_WORDS:
        sentence = _sentence_words(words, spans, text, start)
        pleasant = [
            place for place, word in enumerate(sentence)
            if word in _PLEASANT
            and not _NEGATIONS.intersection(sentence[max(0, place - 2) : place])
        ]
        if pleasant:
            return "The sentence describes being alone as pleasant."
    if phrase in {"nobody", "no one"} and not (
        _HAVE_WORDS.intersection(before[-2:]) or _SUPPORT_WORDS.intersection(rest_of_clause)
    ):
        return (
            'Here "nobody" describes an event, as in "nobody was hurt", not a '
            "lack of support."
        )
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
    if words[start : start + 2] in (["won't", "let"], ["wouldn't", "let"]) and following == "down":
        return '"Won\'t let me down" means "will not disappoint me".'
    if words[start] in {"beat", "beats", "beating"} and _GAMES.intersection(words[end : end + 4]):
        return "The sentence is about winning a game."
    if words[start] in {"hurt", "harmed", "injured"} and (
        "nobody" in before or before[-3:-1] == ["no", "one"]
    ):
        return '"Nobody" before it says that no one was harmed, as in "nobody was hurt".'
    if words[start] == "killing" and before[-1:] and before[-1] in {
        "is", "are", "was", "were", "it's", "that's", "this",
    }:
        return '"It is killing me" is often a figure of speech.'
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
            if (
                pattern["condition"] == "person_after"
                and end < len(words)
                and words[end] == "myself"
            ):
                # "Killing myself" or "hurt myself": the self-harm list covers it.
                start = end
                continue
            if (
                indicator == "physical_violence"
                and pattern["condition"] == "person_after"
                and _threat_wording(words, spans, start)
                and not _person_condition(words, spans, start, end, "person_after")
            ):
                # "He will hit me" is a threat; the threat rules mark it.
                start = end
                continue
            status: MatchStatus = "evidence"
            note = _everyday_meaning(words, spans, text, start, end)
            unclear = False
            if pattern["condition"] and not note:
                note = _person_condition(words, spans, start, end, pattern["condition"])
                if note:
                    # Ordinary only when the object says so; otherwise unclear.
                    note = _everyday_object(
                        words, spans, start, end, pattern["condition"]
                    ) or note
                    unclear = note == UNCLEAR_NOTE
            if is_negated(spans, start, end, pattern["language"]):
                status = "negated"
                note = "A nearby negation probably reverses the meaning."
            elif unclear:
                status = "unclear"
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
