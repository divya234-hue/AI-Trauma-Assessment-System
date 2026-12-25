"""Map common spellings of one word to a single form before matching.

Hinglish has no fixed spelling, so the variants are listed one by one. Guessing
by similarity is avoided on purpose: "shared" is one letter away from "scared".
"""

import re


# First word: the form used in the phrase lists. Others: accepted spellings.
_VARIANTS = """
nahi nahin nahee naheen nahii nhi nhin
darr dar darrr
lagta lagtaa lgta
lagti lagtee lgti
lag lagg lg
raha rha rahaa
rahi rhi rahee
rahe rhe
hai h hay hain hei
hoon hun hoo hu
mujhe mujhko mujhse mje muje mujhy
mere mre
koi koyi koii
paas pas paass
bahut bohot bohut bht bhut bahot
pareshan paresaan pareshaan preshan pareshn
bechain bechen bechaini
akela akelaa
akeli akelee akeley akele
madad madat maddad madadh
chahiye chahie chaiye chahye chaahiye chahiyeh chahiey
dhamki dhamkee dhamkiyan dhamkiyaan dhumki
dhamka dhamkaa dhamkaya dhamkata dhamkate
peecha picha pichha peechha piecha
samajh samaj samjh
mushkil muskil mushkill mushqil
bebas bebass bebus
ghabrahat ghabrahet ghabrahatt
surakshit surakshith
please plz pls plzz pleaseee
help hlp
afraid affraid afriad
scared scard scaredd
threatened threatend threatned threatning threatening threatens
frightened frightend
overwhelmed overwhelmd overwelmed
anyone anyon
don't dont
doesn't doesnt
didn't didnt
can't cant
won't wont
isn't isnt
परेशान परेशां
अकेला अकेले
मदद मद्द
चाहिए चाहिये चाहीए
नहीं नही नहि नहिं
धमकी धमकियां धमकीयां
maarta marta maartha
maarti marti
maarte marte
maara mara maaraa
maari mari
thappad thapad thappar thapar
humein hamein hume hame
jaane jane
khatam khatm khtm
chahti chahati chahtee
chahta chahata
jeena jina jeenaa
khudkushi khudkhushi
nuksaan nuksan nukshan
pahunchayega pahuchayega
daalega dalega
कृपया कृप्या
"""

_CANONICAL = {
    _spelling: _line.split()[0]
    for _line in _VARIANTS.strip().splitlines()
    for _spelling in _line.split()
}
_STRETCHED = re.compile(r"([a-z])\1{2,}")


def _simplify_devanagari(token: str) -> str:
    """Ignore the dot and the moon mark, which many people do not type."""
    return token.replace("\u093c", "").replace("\u0901", "\u0902")


_CANONICAL = {_simplify_devanagari(key): _simplify_devanagari(value)
              for key, value in _CANONICAL.items()}


def canonical_token(token: str) -> str:
    """Return the listed form of a normalized token, or the token itself."""
    token = _simplify_devanagari(token)
    if token in _CANONICAL:
        return _CANONICAL[token]
    # "scaaared" and "pleaseeee": nobody writes three equal letters by rule.
    for repeat in (r"\1", r"\1\1"):
        shorter = _STRETCHED.sub(repeat, token)
        if shorter != token and shorter in _CANONICAL:
            return _CANONICAL[shorter]
    return token
