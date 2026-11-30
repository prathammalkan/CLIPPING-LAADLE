"""Hindi, Urdu, Cyrillic, Greek & Korean in Roman letters ("Hinglish") for captions (Caption Engine v2.0).

Upgrades in v2.0:
- Canonical Devanagari nukta normalization (eliminates dropped chars on \\u0958-\\u095F)
- Natural Hinglish phonetics (d/dh for ड़/ढ़, labial m for ं, preserved initial/medial aa, eh stems)
- Full curated Hindi + English-loanword lexicon (hinglish_lexicon.py)
- Context-aware multi-word phrase disambiguation (transliterate_tokens)
- Hyphenated compound preservation & strict 100% drawable() check
"""
from __future__ import annotations
import re
import unicodedata

try:
    from hinglish_lexicon import HINDI_WORDS, ENGLISH_IN_DEVA, PHRASE_MAP
except ImportError:
    try:
        from .hinglish_lexicon import HINDI_WORDS, ENGLISH_IN_DEVA, PHRASE_MAP
    except ImportError:
        HINDI_WORDS, ENGLISH_IN_DEVA, PHRASE_MAP = {}, {}, {}

_PRECOMPOSED_NUKTA = {
    "\u0958": "क़", "\u0959": "ख़", "\u095A": "ग़", "\u095B": "ज़",
    "\u095C": "ड़", "\u095D": "ढ़", "\u095E": "फ़", "\u095F": "य़",
    # Occasional stray Gujarati ASR homoglyphs mapped to Devanagari
    "ટ": "ट", "ઠ": "ठ", "ડ": "ड", "ઢ": "ढ", "ક": "क", "ખ": "ख",
    "ગ": "ग", "ચ": "च", "જ": "ज", "ત": "त", "દ": "द", "ન": "न",
    "પ": "प", "બ": "ब", "મ": "म", "ય": "य", "ર": "र", "લ": "ल",
    "વ": "व", "સ": "स", "હ": "ह", "ા": "ा", "િ": "ि", "ી": "ी",
    "ુ": "ु", "ૂ": "ू", "ે": "े", "ૈ": "ै", "ો": "ो", "ૌ": "ौ", "ં": "ं",
}
_PRE_TRANS = str.maketrans(_PRECOMPOSED_NUKTA)

_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "ri",
    "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e",
}
_SIGNS = {
    "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e",
}
_CONS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh",
    "ज": "j", "झ": "jh", "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh",
    "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p",
    "फ": "f", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l",
    "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h", "ळ": "l",
}
_NUKTA = {"क": "q", "ख": "kh", "ग": "gh", "ज": "z", "फ": "f", "ड": "d", "ढ": "dh", "य": "y"}
_VIRAMA, _NUKTA_SIGN = "्", "़"
_NASAL = {"ं": "n", "ँ": "n"}
_LABIALS = {"प", "फ", "ब", "भ", "म"}
_OTHER = {"ः": "h", "।": ".", "॥": ".", "ॐ": "om", **{chr(0x0966 + i): str(i) for i in range(10)}}

# Merge legacy base words with comprehensive lexicon
_WORDS = {}
for _d in (HINDI_WORDS, ENGLISH_IN_DEVA):
    for _k, _v in _d.items():
        _ck = _k.translate(_PRE_TRANS)
        _WORDS[_ck] = _v
        _sk = _ck.replace(_NUKTA_SIGN, "")
        if _sk not in _WORDS:
            _WORDS[_sk] = _v

# Pre-normalize PHRASE_MAP keys as well
_NORM_PHRASE_MAP = {}
for _k_tup, _v_tup in PHRASE_MAP.items():
    _nk = tuple(tok.translate(_PRE_TRANS) for tok in _k_tup)
    _NORM_PHRASE_MAP[_nk] = _v_tup

# Safe Latin ASR mishear corrections (strictly non-ambiguous tokens only!)
_LATIN_ASR_MAP = {
    "gem": "game", "gems": "games", "geming": "gaming", "gemer": "gamer",
    "plestesen": "PlayStation", "plestesin": "PlayStation", "plesteshan": "PlayStation",
    "playsteshan": "PlayStation", "pelestesen": "PlayStation",
    "gaij": "guys", "gais": "guys", "gaees": "guys", "gays": "guys",
    "pulis": "police", "kops": "cops", "mishan": "mission", "mishen": "mission",
    "helikaptar": "helicopter", "helikopter": "helicopter",
    "sabskraib": "subscribe", "sabaskraib": "subscribe", "sabskraibar": "subscriber",
    "kamputur": "computer", "kampyootar": "computer",
    "mainkraft": "Minecraft", "maikraft": "Minecraft",
    "kontent": "content", "kriyettar": "creator",
    "yutyub": "YouTube", "sharts": "Shorts",
    "chekpoyint": "checkpoint", "pherari": "Ferrari",
    "jidi": "GTA", "gta": "GTA", "bileev": "believe", "beliv": "believe",
    "alrahait": "alright", "alrait": "alright", "olrait": "alright",
    "garbar": "gadbad", "gadbar": "gadbad", "gadi": "gaadi",
    "larki": "ladki", "larka": "ladka", "pakhar": "pakad", "pakhre": "pakde",
    "problam": "problem", "pahle": "pehle", "baithana": "baithna", "bithana": "baithna",
    "im": "I'm", "ive": "I've", "ill": "I'll", "dont": "don't", "didnt": "didn't",
    "cant": "can't", "wont": "won't", "youre": "you're", "youll": "you'll",
    "hes": "he's", "shes": "she's", "thats": "that's", "whats": "what's", "aint": "ain't",
    "donnys": "Donnie's", "hunkydory": "hunky-dory",
}

DEVANAGARI = re.compile(r"[\u0900-\u097F]")
OTHER_SCRIPT = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
MORE_SCRIPTS = re.compile(r"[\u0370-\u03FF\u0400-\u04FF\uAC00-\uD7A3]")

_CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "zh",
    "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu",
    "я": "ya", "є": "ye", "і": "i", "ї": "yi", "ґ": "g", "ў": "u", "ђ": "dj", "ј": "j",
    "љ": "lj", "њ": "nj", "ћ": "c", "џ": "dz", "ә": "a", "ғ": "g", "қ": "q", "ң": "n",
    "ө": "o", "ұ": "u", "ү": "u", "һ": "h",
}
_GRK = {
    "α": "a", "β": "v", "γ": "g", "δ": "d", "ε": "e", "ζ": "z", "η": "i", "θ": "th",
    "ι": "i", "κ": "k", "λ": "l", "μ": "m", "ν": "n", "ξ": "x", "ο": "o", "π": "p",
    "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "υ": "y", "φ": "f", "χ": "ch", "ψ": "ps", "ω": "o",
}
_K_FIRST = ["g", "kk", "n", "d", "tt", "r", "m", "b", "pp", "s", "ss", "", "j", "jj", "ch", "k", "t", "p", "h"]
_K_VOWEL = ["a", "ae", "ya", "yae", "eo", "e", "yeo", "ye", "o", "wa", "wae", "oe", "yo", "u", "wo", "we", "wi", "yu", "eu", "ui", "i"]
_K_LAST = ["", "k", "k", "k", "n", "n", "n", "t", "l", "k", "m", "l", "l", "l", "p", "l", "m", "p", "p", "t", "t", "ng", "t", "t", "k", "t", "p", "t"]

_UR_WORDS = {
    "ہے": "hai", "ہیں": "hain", "ہوں": "hoon", "ہو": "ho", "ہی": "hi", "یہ": "ye", "وہ": "wo", "کیا": "kya",
    "کیوں": "kyun", "نہیں": "nahi", "نہ": "na", "میں": "main", "میرا": "mera", "میری": "meri", "میرے": "mere",
    "تو": "toh", "کہ": "ke", "کی": "ki", "کا": "ka", "کے": "ke", "کو": "ko", "سے": "se", "پر": "par",
    "اور": "aur", "بھی": "bhi", "تھا": "tha", "تھی": "thi", "تھے": "the", "گیا": "gaya", "گئی": "gayi",
    "رہا": "raha", "رہی": "rahi", "رہے": "rahe", "بہت": "bahut", "اچھا": "accha", "یار": "yaar", "بھائی": "bhai",
    "آپ": "aap", "ہم": "hum", "تم": "tum", "مجھے": "mujhe", "تمہیں": "tumhein", "اب": "ab", "کر": "kar",
    "کرو": "karo", "کرنا": "karna", "دیکھو": "dekho", "چلو": "chalo", "ابھی": "abhi", "کبھی": "kabhi",
    "جی": "ji", "ہاں": "haan", "نا": "na", "اللہ": "Allah", "ٹھیک": "theek", "پتا": "pata", "پتہ": "pata",
    "لیکن": "lekin", "پھر": "phir", "سب": "sab", "کچھ": "kuch", "کون": "kaun", "کہاں": "kahan", "یہاں": "yahan",
    "وہاں": "wahan", "ایک": "ek", "دو": "do", "اپنا": "apna", "اپنی": "apni", "لوگ": "log", "بات": "baat",
    "کام": "kaam", "دن": "din", "آج": "aaj", "کل": "kal", "بس": "bas", "شکریہ": "shukriya", "واہ": "wah",
    "گھر": "ghar", "ہوا": "hua", "ہوئی": "hui", "ہوئے": "hue", "اس": "us", "ان": "un", "جو": "jo", "جب": "jab",
    "تب": "tab", "مگر": "magar", "پاکستان": "Pakistan", "زندگی": "zindagi", "پیسے": "paise", "روپے": "rupay",
}
_UR_CONS = {
    "ب": "b", "پ": "p", "ت": "t", "ٹ": "t", "ث": "s", "ج": "j", "چ": "ch", "ح": "h", "خ": "kh",
    "د": "d", "ڈ": "d", "ذ": "z", "ر": "r", "ڑ": "r", "ز": "z", "ژ": "zh", "س": "s", "ش": "sh",
    "ص": "s", "ض": "z", "ط": "t", "ظ": "z", "غ": "gh", "ف": "f", "ق": "q", "ک": "k", "ك": "k",
    "گ": "g", "ل": "l", "م": "m", "ن": "n", "ہ": "h", "ه": "h", "ة": "a", "ھ": "h",
}
_UR_MARKS = {"َ": "a", "ِ": "i", "ُ": "u", "ّ": "", "ْ": "", "ً": "an", "ٰ": "a"}
_UR_DIGITS = {**{chr(0x06F0 + i): str(i) for i in range(10)}, **{chr(0x0660 + i): str(i) for i in range(10)}}


def canonicalize_deva(text: str) -> str:
    """Normalizes precomposed nukta chars and stray Indic homoglyphs to canonical Devanagari."""
    return (text or "").translate(_PRE_TRANS)


def has_devanagari(text: str) -> bool:
    return bool(DEVANAGARI.search(text or ""))


def has_urdu(text: str) -> bool:
    return bool(OTHER_SCRIPT.search(text or ""))


def needs_roman(text: str) -> bool:
    text = text or ""
    return bool(DEVANAGARI.search(text) or OTHER_SCRIPT.search(text) or MORE_SCRIPTS.search(text))


def drawable(text: str) -> bool:
    """Strict 100% check: True ONLY if every alphabetic char is drawable by bundled Latin fonts."""
    return not any(ch.isalpha() and not (ord(ch) < 0x250 or 0x1E00 <= ord(ch) <= 0x1EFF) for ch in (text or ""))


def is_latin_drawable(text: str) -> bool:
    return drawable(text)


def clean_hinglish_token(tok: str) -> str:
    """Normalize safe Latin ASR tokens while preserving casing, apostrophes, hyphens & punctuation."""
    if not tok:
        return ""
    m = re.match(r"^([^\w\u0900-\u097F]*)(.*?)([^\w\u0900-\u097F]*)$", str(tok))
    if not m:
        return str(tok)
    pfx, core, sfx = m.groups()
    if not core:
        return str(tok)
    low = core.lower()
    if core in _WORDS:
        repl = _WORDS[core]
    elif low in _LATIN_ASR_MAP:
        repl = _LATIN_ASR_MAP[low]
        if core.isupper() and len(core) > 1:
            repl = repl.upper()
        elif core[0].isupper() and repl:
            repl = repl[0].upper() + repl[1:]
    else:
        repl = core
    return f"{pfx}{repl}{sfx}"


def _letters(run: str) -> str:
    out = []
    for ch in unicodedata.normalize("NFD", run):
        if unicodedata.combining(ch):
            continue
        low = ch.lower()
        r = _CYR.get(low, _GRK.get(low))
        if r is None:
            out.append(ch)
        else:
            out.append(r.capitalize() if ch != low and r else r)
    return "".join(out)


def _korean(run: str) -> str:
    out = []
    for ch in run:
        n = ord(ch) - 0xAC00
        out.append(_K_FIRST[n // 588] + _K_VOWEL[n % 588 // 28] + _K_LAST[n % 28] if 0 <= n < 11172 else ch)
    return "".join(out)


def _word(w: str) -> str:
    w = canonicalize_deva(w)
    if w in _WORDS:
        return _WORDS[w]
    w_no_nukta = w.replace(_NUKTA_SIGN, "")
    if w_no_nukta in _WORDS:
        return _WORDS[w_no_nukta]

    # Handle hyphenated Devanagari compounds cleanly (e.g. बात-बात -> baat-baat)
    if "-" in w:
        parts = [p for p in w.split("-") if p]
        if len(parts) > 1:
            return "-".join(_word(p) for p in parts)

    units, i = [], 0
    while i < len(w):
        ch = w[i]
        nxt = w[i + 1] if i + 1 < len(w) else ""
        nxt2 = w[i + 2] if i + 2 < len(w) else ""

        # Ligatures: क्ष, ज्ञ, च्छ
        if ch == "क" and nxt == _VIRAMA and nxt2 == "ष":
            after_lig = w[i + 3] if i + 3 < len(w) else ""
            if after_lig == _VIRAMA:
                units.append(["ksh", None, True, False])
                i += 4
            elif after_lig in _SIGNS:
                units.append(["ksh", _SIGNS[after_lig], True, False])
                i += 4
            else:
                units.append(["ksh", "a", True, True])
                i += 3
            continue
        if ch == "ज" and nxt == _VIRAMA and nxt2 == "ञ":
            after_lig = w[i + 3] if i + 3 < len(w) else ""
            if after_lig in _SIGNS:
                units.append(["gy", _SIGNS[after_lig], True, False])
                i += 4
            else:
                units.append(["gy", "a", True, True])
                i += 3
            continue
        if ch == "च" and nxt == _VIRAMA and nxt2 == "छ":
            after_lig = w[i + 3] if i + 3 < len(w) else ""
            if after_lig in _SIGNS:
                units.append(["cch", _SIGNS[after_lig], True, False])
                i += 4
            else:
                units.append(["cch", "a", True, True])
                i += 3
            continue

        if ch in _CONS:
            c = _CONS[ch]
            if nxt == _NUKTA_SIGN:
                c = _NUKTA.get(ch, c)
                i += 1
                nxt = w[i + 1] if i + 1 < len(w) else ""
            if nxt == _VIRAMA:
                units.append([c, None, True, False])
                i += 2
                continue
            if nxt in _SIGNS:
                units.append([c, _SIGNS[nxt], True, False])
                i += 2
                continue
            units.append([c, "a", True, True])
        elif ch in _VOWELS:
            units.append(["", _VOWELS[ch], False, False])
        elif ch in _NASAL:
            # Labial anusvara: ं before प, फ, ब, भ, म -> 'm'
            nas = "m" if (ch == "ं" and nxt in _LABIALS) else "n"
            if units:
                units[-1][1] = (units[-1][1] or "") + nas
                units[-1][3] = False
                units[-1].append("nasal")
            else:
                units.append([nas, None, True, False])
        elif ch in _OTHER:
            units.append([_OTHER[ch], None, False, False])
        elif ch in (_NUKTA_SIGN, _VIRAMA):
            pass
        else:
            units.append([ch, None, False, False])
        i += 1

    letters = [u for u in units if u[2] or u[1]]
    if len(letters) > 1 and letters[-1][3]:
        letters[-1][1] = None
    for k in range(len(letters) - 2, 0, -1):
        u, before, after = letters[k], letters[k - 1], letters[k + 1]
        if u[3] and before[1] and after[2] and after[1] and "nasal" not in before:
            u[1] = None

    # Shorten word-final long vowels (aa->a, ee->i, oo->u) or prevocalic vowels,
    # NEVER shorten initial 'aa' (आता -> aata, आगे -> aage) or stressed first syllable 'aa' (मारा -> maara)!
    short = {"aa": "a", "ee": "i", "oo": "u"}
    for k, u in enumerate(letters):
        if u[1] in short:
            after = letters[k + 1] if k + 1 < len(letters) else None
            if after is None:
                u[1] = short[u[1]]
            elif not after[2] and after[1]:  # followed directly by standalone vowel (e.g. जाओ -> jao, चाहिए -> chahiye)
                u[1] = short[u[1]]

    out = "".join(u[0] + (u[1] or "") for u in units)

    # Natural Hinglish surface polish for unseen Hindi words
    out = re.sub(r"ie$", "iye", out)
    out = re.sub(r"aai$", "aayi", out)
    out = re.sub(r"aae", "aaye", out)
    out = re.sub(r"au([ng])", r"ao\1", out)
    return out


def _urdu_word(w: str) -> str:
    if w in _UR_WORDS:
        return _UR_WORDS[w]
    out, prev_cons = [], False
    for i, ch in enumerate(w):
        first, last = i == 0, i == len(w) - 1
        nxt = w[i + 1] if i + 1 < len(w) else ""
        if ch in _UR_MARKS:
            out.append(_UR_MARKS[ch])
            prev_cons = False
            continue
        if ch in _UR_DIGITS:
            out.append(_UR_DIGITS[ch])
            prev_cons = False
            continue
        if ch == "ھ":
            out.append("h")
            continue
        if ch in "اآ":
            out.append("aa" if ch == "آ" else "a")
            prev_cons = False
            continue
        if ch in "وؤ":
            if first or not prev_cons:
                out.append("w")
                prev_cons = True
            else:
                out.append("o")
                prev_cons = False
            continue
        if ch in "یيئى":
            if first:
                out.append("y")
                prev_cons = True
            else:
                out.append("i" if last else "ee" if prev_cons and nxt not in "اآوؤ" else "y")
                prev_cons = out[-1] == "y"
            continue
        if ch == "ے":
            out.append("e")
            prev_cons = False
            continue
        if ch == "ں":
            out.append("n")
            continue
        if ch in "عء":
            continue
        c = _UR_CONS.get(ch)
        if c is None:
            out.append(ch)
            prev_cons = False
            continue
        if ch in "ہه" and last and prev_cons:
            out.append("a")
            prev_cons = False
            continue
        if (prev_cons and i == 1) or (prev_cons and i == 2 and w[1] == "ھ"):
            out.append("a")
        out.append(c)
        prev_cons = True
    s = "".join(out)
    if re.fullmatch(r"[a-z]{2,}", s) and not re.search(r"[aeiou]", s):
        s = s[:-1] + "a" + s[-1]
    return s


_HINDI_RUN = r"[\u0900-\u097F]+(?:-[\u0900-\u097F]+)*"
_URDU_RUN = r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]+"


def to_roman(text: str) -> str:
    """Convert any Hindi, Urdu, Cyrillic, Greek, or Korean words to natural Hinglish."""
    text = canonicalize_deva(text or "")
    stripped = text.strip()
    if stripped.lower() in _LATIN_ASR_MAP:
        return clean_hinglish_token(text)
    if DEVANAGARI.search(text):
        text = re.sub(_HINDI_RUN, lambda m: _word(m.group(0)), text)
    if OTHER_SCRIPT.search(text):
        text = text.replace("،", ",").replace("؟", "?").replace("۔", ".")
        text = re.sub(_URDU_RUN, lambda m: _urdu_word(m.group(0)), text)
    if MORE_SCRIPTS.search(text):
        text = "".join(
            unicodedata.normalize("NFD", ch)
            if "\u0370" <= ch <= "\u04FF" or "\u1F00" <= ch <= "\u1FFF"
            else ch
            for ch in text
        )
        text = re.sub(r"[\uAC00-\uD7A3]+", lambda m: _korean(m.group(0)), text)
        text = unicodedata.normalize("NFC", re.sub(r"[\u0370-\u03FF\u0400-\u04FF\u0300-\u036F]+", lambda m: _letters(m.group(0)), text))
    return clean_hinglish_token(text)


def transliterate(text: str) -> str:
    return to_roman(text)


def transliterate_tokens(tokens: list[str]) -> list[str]:
    """Context-aware Hinglish transliteration over a sequence of tokens (1-to-1 length preserving).

    Applies multi-word phrase disambiguation (e.g. 'आई नो' -> 'I KNOW', 'जेट्स की' -> 'JET SKI')
    before per-token Hinglish conversion, preserving karaoke timing alignment.
    """
    n = len(tokens)
    out = [None] * n
    norm_cores = []
    for tok in tokens:
        pure = re.sub(r'[\u0964\u0965.,?!;"\'()\[\]]', " ", tok).strip()
        norm_cores.append(canonicalize_deva(pure))

    i = 0
    while i < n:
        matched = False
        # Try 3-word then 2-word phrase match
        for span in (3, 2):
            if i + span <= n:
                key = tuple(norm_cores[i:i + span])
                if key in _NORM_PHRASE_MAP:
                    repls = _NORM_PHRASE_MAP[key]
                    for k in range(span):
                        out[i + k] = repls[k].upper()
                    i += span
                    matched = True
                    break
        if not matched:
            raw = tokens[i]
            pure = re.sub(r'[\u0964\u0965.,?!;"()\[\]]', " ", raw).strip()
            pure = pure.replace("’", "'").replace("‘", "'")
            if not pure:
                out[i] = ""
            else:
                # Handle unexpected multi-word tokens cleanly word-by-word
                sub_parts = [p for p in pure.split() if p]
                res_parts = []
                for sp in sub_parts:
                    rom = to_roman(sp).strip()
                    rom = re.sub(r"[^A-Za-z0-9'\-]", "", rom).upper()
                    if rom:
                        res_parts.append(rom)
                out[i] = " ".join(res_parts)
            i += 1
    return out
