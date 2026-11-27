"""Hindi, Urdu, Cyrillic, Greek & Korean in Roman letters ("Hinglish") for captions (PeakCut MIT studio/roman.py).

Full dictionary + right-to-left medial schwa deletion + Urdu short-vowel insertion + strict 100% drawable() check.
"""
from __future__ import annotations
import re
import unicodedata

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
    "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l",
    "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h", "ळ": "l",
    "क़": "q", "ख़": "kh", "ग़": "gh", "ज़": "z", "फ़": "f", "ड़": "r", "ढ़": "rh", "य़": "y",
}
_NUKTA = {"क": "q", "ख": "kh", "ग": "gh", "ज": "z", "फ": "f", "ड": "r", "ढ": "rh", "य": "y"}
_VIRAMA, _NUKTA_SIGN = "्", "़"
_NASAL = {"ं": "n", "ँ": "n"}
_OTHER = {"ः": "h", "।": ".", "॥": ".", "ॐ": "om", **{chr(0x0966 + i): str(i) for i in range(10)}}

_WORDS = {
    # Core Hindi particles and verbs (casual creator WhatsApp Hinglish)
    "में": "mein", "मैं": "main", "हैं": "hain", "है": "hai", "नहीं": "nahi", "नही": "nahi",
    "हूँ": "hoon", "हूं": "hoon", "हो": "ho", "क्या": "kya", "क्यों": "kyun", "क्यूँ": "kyun",
    "यह": "yeh", "वह": "woh", "और": "aur", "भी": "bhi", "ही": "hi", "की": "ki",
    "जी": "ji", "तो": "toh", "हाँ": "haan", "हां": "haan", "यहाँ": "yahan", "यहां": "yahan",
    "वहाँ": "wahan", "वहां": "wahan", "कहाँ": "kahan", "कहां": "kahan", "थी": "thi", "था": "tha", "थे": "the",
    "रही": "rahi", "रहा": "raha", "रहे": "rahe", "कभी": "kabhi", "अभी": "abhi", "सभी": "sabhi", "भाई": "bhai",
    "भाईयो": "bhaiyo", "भाइयों": "bhaiyo", "दोस्तो": "dosto", "दोस्तों": "dosto", "यार": "yaar", "यारों": "yaaron",
    "मुझे": "mujhe", "तुम": "tum", "हम": "hum", "आप": "aap", "बहुत": "bahut", "बड़ा": "bada", "बड़ी": "badi",
    "अच्छा": "accha", "ठीक": "theek", "लिए": "liye", "न": "na", "को": "ko",
    "से": "se", "पर": "par", "का": "ka", "के": "ke", "कि": "ki", "जो": "jo",
    "जब": "jab", "तब": "tab", "अब": "ab", "बस": "bas", "फिर": "phir", "लेकिन": "lekin",
    "मजा": "maza", "मज़ा": "maza", "एकदम": "ekdam", "मस्त": "mast", "बवाल": "bawaal",
    "देख": "dekh", "देखो": "dekho", "सुन": "sun", "सुनो": "suno", "चलो": "chalo", "चल": "chal",
    "रुक": "ruk", "रुको": "ruko", "भाग": "bhaag", "भागो": "bhaago", "पकड़": "pakad", "पकड़": "pakad",
    "मार": "maar", "मारो": "maaro", "जीत": "jeet", "गया": "gaya", "गई": "gayi", "गए": "gaye",
    "खत्म": "khatam", "टाटा": "tata", "बाय": "bye", "शाबाश": "shabash", "अरे": "arey", "ओहो": "oho",

    # Gaming Loanwords & Terms (Standard English / Creator Spelling)
    "गेम": "game", "गेम्स": "games", "गेमिंग": "gaming", "गेमर": "gamer",
    "प्लेस्टेशन": "PlayStation", "प्लेस्टेशन5": "PS5", "प्लेस्टेशन५": "PS5", "पीएस": "PS", "पीएस5": "PS5",
    "एक्सबॉक्स": "Xbox", "माइनक्राफ्ट": "Minecraft", "जीटीए": "GTA", "जीटीए5": "GTA 5", "जीटीए6": "GTA 6",
    "पबजी": "PUBG", "बीजीएमआई": "BGMI", "फ्रीफायर": "Free Fire",
    "कंट्रोलर": "controller", "जॉयस्टिक": "joystick", "कीबोर्ड": "keyboard", "माउस": "mouse",
    "हैकर": "hacker", "चीटर": "cheater", "नूब": "noob", "प्रो": "pro",
    "किल": "kill", "किल्स": "kills", "गन": "gun", "गन्स": "guns", "वेपन": "weapon", "स्नाइपर": "sniper",
    "हेडशॉट": "headshot", "आर्मर": "armor", "हेल्थ": "health", "लेवल": "level",
    "मिशन": "mission", "चेकपॉइंट": "checkpoint", "स्टंट": "stunt", "चैलेंज": "challenge",
    "कार": "car", "कारें": "cars", "गाड़ी": "gaadi", "गाड़ी": "gaadi", "गाड़ियां": "gaadiyan", "गाड़ियां": "gaadiyan",
    "पुलिस": "police", "कॉप्स": "cops", "हेलीकॉप्टर": "helicopter", "हेलिकॉप्टर": "helicopter",
    "प्लेन": "plane", "टैंक": "tank", "बोट": "boat", "बाइक": "bike",
    "मैप": "map", "लॉबी": "lobby", "सर्वर": "server", "बूयाह": "Booyah", "क्लच": "clutch",
    "ड्रॉप": "drop", "एयरड्रॉप": "airdrop", "लूट": "loot", "रिवाइव": "revive",
    "एनिमी": "enemy", "एनीमी": "enemy", "टीम": "team", "टीममेट": "teammate", "स्क्वाड": "squad",
    "रॉबरी": "robbery", "बैंक": "bank", "चोरी": "chori", "मनी": "money", "कैश": "cash",

    # YouTube & Creator Community Words
    "गाइज": "guys", "गाइस": "guys", "गैस": "guys", "ब्रो": "bro",
    "वीडियो": "video", "विडियो": "video", "शॉर्ट्स": "Shorts", "यूट्यूब": "YouTube", "चैनल": "channel",
    "सब्सक्राइब": "subscribe", "सब्सक्राइबर": "subscriber", "सब्सक्राइबर्स": "subscribers",
    "लाइक": "like", "शेयर": "share", "कमेंट": "comment", "फॉलो": "follow",
    "बेल": "bell", "आइकन": "icon", "लिंक": "link", "डिस्क्रिप्शन": "description",
    "स्ट्रीम": "stream", "स्ट्रीमर": "streamer", "लाइव": "live", "चैट": "chat",
    "सुपरचैट": "Super Chat", "व्यूज": "views", "कंटेंट": "content", "क्रिएटर": "creator",
    "वायरल": "viral", "ट्रेंडिंग": "trending",

    # Tech & Device Words
    "कंप्यूटर": "computer", "कम्प्यूटर": "computer", "पीसी": "PC", "लैपटॉप": "laptop",
    "मोबाइल": "mobile", "फोन": "phone", "स्क्रीन": "screen", "डिस्प्ले": "display",
    "कैमरा": "camera", "माइक": "mic", "हेडफोन": "headphone", "हेडफोन्स": "headphones",
    "इंटरनेट": "internet", "वाईफाई": "WiFi", "डाउनलोड": "download", "अपलोड": "upload",
    "अपडेट": "update", "सेटिंग्स": "settings", "ग्राफिक्स": "graphics", "एफपीएस": "FPS",
    "ओपी": "OP", "जीजी": "GG", "लॉल": "LOL",
}

# Phonetic loanword repairs for Whisper / speech-engine Latin-script mishears
_PHONETIC_LOANWORD_MAP = {
    "gem": "game",
    "gems": "games",
    "geming": "gaming",
    "gemer": "gamer",
    "plestesen": "PlayStation",
    "plestesin": "PlayStation",
    "plesteshan": "PlayStation",
    "playsteshan": "PlayStation",
    "pelestesen": "PlayStation",
    "gaij": "guys",
    "gais": "guys",
    "gaees": "guys",
    "gees": "guys",
    "gays": "guys",
    "kaar": "car",
    "kaare": "cars",
    "pulis": "police",
    "kops": "cops",
    "mishan": "mission",
    "mishen": "mission",
    "helikaptar": "helicopter",
    "helikopter": "helicopter",
    "sabskraib": "subscribe",
    "sabaskraib": "subscribe",
    "sabskraibar": "subscriber",
    "kamputur": "computer",
    "kampyootar": "computer",
    "mainkraft": "Minecraft",
    "maikraft": "Minecraft",
    "chaleng": "challenge",
    "chalenge": "challenge",
    "kontent": "content",
    "kriyettar": "creator",
    "fon": "phone",
    "mobail": "mobile",
    "skrin": "screen",
    "chik": "theek",
    "maja": "maza",
    "achha": "accha",
    "bhaii": "bhai",
    "bhaio": "bhaiyo",
    "yutyub": "YouTube",
    "sharts": "Shorts",
    "chanel": "channel",
    "chekpoyint": "checkpoint",
    "stunt": "stunt",
    "jidi": "GTA",
    "jitiye": "GTA",
    "jiteey": "GTA",
    "gta": "GTA",
    "esiks": "6",
    "esik": "6",
    "traay": "try",
    "trai": "try",
    "bileev": "believe",
    "beliv": "believe",
    "svagat": "swagat",
    "rest": "arrest",
    "erest": "arrest",
    # Common Whisper ASR acoustic phonetic mishears in Hindi / Hinglish
    "chhoram": "chori",
    "chhori": "chori",
    "choraam": "chori",
    "chhoran": "chori",
    "choram": "chori",
    "choree": "chori",
    "churee": "chori",
    "tari": "teri",
    "teree": "teri",
    "meree": "meri",
    "betna": "baithna",
    "baithana": "baithna",
    "bithana": "baithna",
    "garbar": "gadbad",
    "gadbar": "gadbad",
    "gadi": "gaadi",
    "aalrait": "Alright",
    "alrahait": "Alright",
    "alrait": "Alright",
    "olrait": "Alright",
    "vais": "Vice",
    "siti": "City",
    "larki": "ladki",
    "larka": "ladka",
    "pakhar": "pakad",
    "pakhre": "pakde",
    "problam": "problem",
    "bat": "but",
    "oke": "okay",
    "staart": "start",
    "cheking": "checking",
    "pahle": "pehle",
}


def clean_hinglish_token(tok: str) -> str:
    """Normalize phonetic loanwords & Hinglish spelling while preserving casing and punctuation."""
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
    elif core in _PHONETIC_LOANWORD_MAP:
        repl = _PHONETIC_LOANWORD_MAP[core]
    elif low in _PHONETIC_LOANWORD_MAP:
        repl = _PHONETIC_LOANWORD_MAP[low]
        if core.isupper() and len(core) > 1:
            repl = repl.upper()
        elif core[0].isupper() and repl:
            repl = repl[0].upper() + repl[1:]
    else:
        repl = core
    return f"{pfx}{repl}{sfx}"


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


def has_devanagari(text: str) -> bool:
    return bool(DEVANAGARI.search(text or ""))


def has_urdu(text: str) -> bool:
    return bool(OTHER_SCRIPT.search(text or ""))


def needs_roman(text: str) -> bool:
    text = text or ""
    return bool(DEVANAGARI.search(text) or OTHER_SCRIPT.search(text) or MORE_SCRIPTS.search(text))


def drawable(text: str) -> bool:
    """Strict 100% check: True ONLY if every alphabetic char is drawable by bundled Latin fonts (zero tofu boxes)."""
    return not any(ch.isalpha() and not (ord(ch) < 0x250 or 0x1E00 <= ord(ch) <= 0x1EFF) for ch in (text or ""))


def is_latin_drawable(text: str) -> bool:
    return drawable(text)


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
    if w in _WORDS:
        return _WORDS[w]
    units, i = [], 0
    while i < len(w):
        ch = w[i]
        nxt = w[i + 1] if i + 1 < len(w) else ""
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
            if units:
                units[-1][1] = (units[-1][1] or "") + "n"
                units[-1][3] = False
                units[-1].append("nasal")
            else:
                units.append(["n", None, True, False])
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
    short = {"aa": "a", "ee": "i", "oo": "u"}
    for k, u in enumerate(letters):
        if u[1] in short:
            after = letters[k + 1] if k + 1 < len(letters) else None
            if after is None or after[1]:
                u[1] = short[u[1]]
    return "".join(u[0] + (u[1] or "") for u in units)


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


_HINDI_RUN = r"[\u0900-\u097F]+"
_URDU_RUN = r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]+"


def to_roman(text: str) -> str:
    """Convert any Hindi, Urdu, Cyrillic, Greek, or Korean words to natural Roman/Hinglish with loanword restoration."""
    text = text or ""
    if text.strip() in _PHONETIC_LOANWORD_MAP or text.strip().lower() in _PHONETIC_LOANWORD_MAP:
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
