"""Pixel-measured, zero-jitter word-pop ASS caption & vector hook engine (thread-safe, zero tofu boxes)."""
from __future__ import annotations
import re
import struct
import threading
from pathlib import Path
from PIL import ImageFont
from . import roman

ROOT_DIR = Path(__file__).resolve().parents[2]
FONTS_DIR = ROOT_DIR / "assets" / "fonts"

# ASS colors are BGR hex (&HBBGGRR)
PRESETS = {
    "timely":  {"label": "Timely Yellow Karaoke", "font": "Montserrat ExtraBold", "ttf": "Montserrat-ExtraBold.ttf", "size": 98,  "pri": "FFFFFF", "active": "00E5FF", "strong": "00E5FF", "out": "000000", "ow": 8, "pop": 108, "upper": True,  "wpl": 4, "mode": "reveal", "shadow": 3},
    "bounce":  {"label": "Bounce (Yellow)", "font": "Poppins ExtraBold",    "ttf": "Poppins-ExtraBold.ttf",    "size": 122, "pri": "FFFFFF", "active": "00F0FF", "strong": "00D7FF", "out": "000000", "ow": 9, "pop": 113, "upper": True,  "wpl": 3, "mode": "pos",    "shadow": 4},
    "hormozi": {"label": "Hormozi Reveal",  "font": "Montserrat ExtraBold", "ttf": "Montserrat-ExtraBold.ttf", "size": 116, "pri": "FFFFFF", "active": "00E5FF", "strong": "00FF66", "out": "000000", "ow": 9, "pop": 112, "upper": True,  "wpl": 3, "mode": "reveal", "shadow": 4},
    "hype":    {"label": "Hype (Red/Gold)", "font": "Anton",                "ttf": "Anton-Regular.ttf",        "size": 146, "pri": "FFFFFF", "active": "3C3CFF", "strong": "00D7FF", "out": "000000", "ow": 9, "pop": 115, "upper": True,  "wpl": 2, "mode": "pos",    "shadow": 3},
    "mrbeast": {"label": "MrBeast (Lime)",  "font": "Anton",                "ttf": "Anton-Regular.ttf",        "size": 142, "pri": "FFFFFF", "active": "00FF00", "strong": "00E5FF", "out": "000000", "ow": 9, "pop": 114, "upper": True,  "wpl": 3, "mode": "pos",    "shadow": 3},
    "pill":    {"label": "Highlight Pill",  "font": "Montserrat ExtraBold", "ttf": "Montserrat-ExtraBold.ttf", "size": 106, "pri": "FFFFFF", "active": "00E5FF", "strong": "00E5FF", "out": "000000", "ow": 4, "pop": 106, "upper": True,  "wpl": 3, "mode": "pill",   "shadow": 1},
    "oneword": {"label": "One Word Punch",  "font": "Anton",                "ttf": "Anton-Regular.ttf",        "size": 168, "pri": "FFFFFF", "active": "00F0FF", "strong": "3C3CFF", "out": "000000", "ow": 10, "pop": 116, "upper": True, "wpl": 1, "mode": "pos",    "shadow": 4},
    "cine":    {"label": "Pro Cinematic",   "font": "Montserrat ExtraBold", "ttf": "Montserrat-ExtraBold.ttf", "size": 94,  "pri": "D8D8D8", "active": "1F5AFF", "strong": "FFFFFF", "out": "000000", "ow": 3, "pop": 108, "upper": False, "wpl": 4, "mode": "pos",    "shadow": 4},
    "clean":   {"label": "Clean Minimal",   "font": "Poppins ExtraBold",    "ttf": "Poppins-ExtraBold.ttf",    "size": 92,  "pri": "FFFFFF", "active": "6BD7FF", "strong": "FFFFFF", "out": "000000", "ow": 6, "pop": 106, "upper": False, "wpl": 4, "mode": "pos",    "shadow": 3},
    "neon":    {"label": "GTA Neon Glow",   "font": "Montserrat ExtraBold", "ttf": "Montserrat-ExtraBold.ttf", "size": 108, "pri": "FFFF00", "active": "7F00FF", "strong": "00FFFF", "out": "000000", "ow": 8, "pop": 112, "upper": True,  "wpl": 3, "mode": "pos",    "shadow": 4},
    "fire":    {"label": "Fire Flame",      "font": "Anton",                "ttf": "Anton-Regular.ttf",        "size": 134, "pri": "FFFFFF", "active": "006BFF", "strong": "00D7FF", "out": "000000", "ow": 9, "pop": 114, "upper": True,  "wpl": 3, "mode": "pos",    "shadow": 4},
    "ice":     {"label": "Ice Cool",        "font": "Poppins ExtraBold",    "ttf": "Poppins-ExtraBold.ttf",    "size": 110, "pri": "FFF4E0", "active": "F8BD38", "strong": "FFFFFF", "out": "1A0E04", "ow": 8, "pop": 110, "upper": True,  "wpl": 3, "mode": "pos",    "shadow": 3},
}

HOOK_STYLES = {
    "pill":    {"label": "TikTok White Pill", "fg": "0E1014", "bg": "FFFFFF", "out": "000000", "ow": 0, "box": True,  "radius": 28},
    "yellow":  {"label": "Viral Yellow Box",  "fg": "0E1014", "bg": "00E5FF", "out": "000000", "ow": 0, "box": True,  "radius": 24},
    "red":     {"label": "Breaking Red Box",  "fg": "FFFFFF", "bg": "2B2BFF", "out": "000000", "ow": 0, "box": True,  "radius": 24},
    "dark":    {"label": "Dark Translucent",  "fg": "FFFFFF", "bg": "141210", "out": "000000", "ow": 0, "box": True,  "radius": 26},
    "outline": {"label": "Bold White Stroke", "fg": "FFFFFF", "bg": None,     "out": "000000", "ow": 9, "box": False, "radius": 0},
    "classic": {"label": "Yellow Stroke",     "fg": "00E5FF", "bg": None,     "out": "000000", "ow": 9, "box": False, "radius": 0},
}

DEVANAGARI_FONT = ("Noto Sans Devanagari", "NotoSansDevanagari-Bold.ttf")

MAX_WORD_DUR = 0.95
TAIL = 0.28
_FONT_LOCK = threading.Lock()
_FONT_CACHE: dict[str, "_FontMetric"] = {}


def _t(sec: float) -> str:
    cs = max(0, int(round(float(sec) * 100)))
    hh = cs // 360000
    mm = (cs % 360000) // 6000
    ss = (cs % 6000) / 100.0
    return f"{hh}:{mm:02d}:{ss:05.2f}"


def _esc(text: str) -> str:
    return str(text or "").replace("\\", "").replace("{", "").replace("}", "").replace("\n", " ").strip()


def _bgr_luma(bgr: str) -> float:
    b, g, r = int(bgr[0:2], 16), int(bgr[2:4], 16), int(bgr[4:6], 16)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


class _FontMetric:
    """Thread-safe TrueType OS/2 + Pillow metric parser matching libass PlayRes units."""

    def __init__(self, path: Path):
        self.path = path
        self.upm = 1000
        self.asc = 900
        self.desc = 250
        self.cap = 700
        try:
            raw = path.read_bytes()
            num_tables = struct.unpack(">H", raw[4:6])[0]
            tables = {}
            for i in range(num_tables):
                off = 12 + i * 16
                tag = raw[off : off + 4].decode("latin1")
                t_off, t_len = struct.unpack(">II", raw[off + 8 : off + 16])
                tables[tag] = raw[t_off : t_off + t_len]
            if "head" in tables:
                self.upm = struct.unpack(">H", tables["head"][18:20])[0] or 1000
            if "OS/2" in tables and len(tables["OS/2"]) >= 78:
                self.asc, self.desc = struct.unpack(">HH", tables["OS/2"][74:78])
                if len(tables["OS/2"]) >= 90:
                    cap = struct.unpack(">h", tables["OS/2"][88:90])[0]
                    if cap > 0:
                        self.cap = cap
            self._pil = ImageFont.truetype(str(path), 200)
        except Exception:
            self._pil = None

    def em(self, ass_size: float) -> float:
        total = max(1, self.asc + self.desc)
        return ass_size * self.upm / total

    def width(self, text: str, ass_size: float) -> float:
        if not text:
            return 0.0
        if self._pil is not None:
            with _FONT_LOCK:
                return float(self._pil.getlength(text)) * (self.em(ass_size) / 200.0)
        return len(text) * ass_size * 0.52

    def cap_shift(self, ass_size: float) -> float:
        total = max(1, self.asc + self.desc)
        return ass_size * ((self.asc - self.cap / 2.0) / total - 0.5)


def _get_font(ttf_name: str) -> _FontMetric:
    with _FONT_LOCK:
        if ttf_name not in _FONT_CACHE:
            p = FONTS_DIR / ttf_name
            if not p.exists():
                p = FONTS_DIR / "Poppins-ExtraBold.ttf"
            _FONT_CACHE[ttf_name] = _FontMetric(p)
        return _FONT_CACHE[ttf_name]


def _round_rect_path(x0: float, y0: float, x1: float, y1: float, r: float) -> str:
    r = min(r, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
    k = r * 0.5522847
    return (
        f"m {x0 + r:.1f} {y0:.1f} "
        f"l {x1 - r:.1f} {y0:.1f} "
        f"b {x1 - r + k:.1f} {y0:.1f} {x1:.1f} {y0 + r - k:.1f} {x1:.1f} {y0 + r:.1f} "
        f"l {x1:.1f} {y1 - r:.1f} "
        f"b {x1:.1f} {y1 - r + k:.1f} {x1 - r + k:.1f} {y1:.1f} {x1 - r:.1f} {y1:.1f} "
        f"l {x0 + r:.1f} {y1:.1f} "
        f"b {x0 + r - k:.1f} {y1:.1f} {x0:.1f} {y1 - r + k:.1f} {x0:.1f} {y1 - r:.1f} "
        f"l {x0:.1f} {y0 + r:.1f} "
        f"b {x0:.1f} {y0 + r - k:.1f} {x0 + r - k:.1f} {y0:.1f} {x0 + r:.1f} {y0:.1f}"
    )


def clean_words(words: list[dict]) -> list[dict]:
    ws = [dict(w, w=_esc(w.get("w", ""))) for w in (words or []) if _esc(w.get("w", ""))]
    ws.sort(key=lambda w: float(w["s"]))
    for i, w in enumerate(ws):
        s = max(0.0, float(w["s"]))
        e = min(float(w["e"]), s + MAX_WORD_DUR)
        if i + 1 < len(ws):
            e = min(e, float(ws[i + 1]["s"]))
        w["s"] = s
        w["e"] = max(e, s + 0.08)
    return ws


def group_words(ws: list[dict], wpl: int, max_chars: int = 20) -> list[list[dict]]:
    groups: list[list[dict]] = []
    cur: list[dict] = []
    for w in ws:
        if cur and (
            len(cur) >= wpl
            or sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > max_chars
            or w["s"] - cur[-1]["e"] > 0.55
            or cur[-1]["w"][-1:] in ".?!।"
        ):
            groups.append(cur)
            cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups


def _hook_events(
    hook: str,
    hook_style: str,
    hook_end: float,
    hook_y: int,
    W: int,
    H: int,
    lang: str,
    scale: float = 1.0,
) -> list[str]:
    text = _esc(hook)
    if not text:
        return []
    hs = HOOK_STYLES.get(hook_style, HOOK_STYLES["pill"])
    # Check actual characters in hook (never rely on lang == "hi" — prevents tofu boxes in Hinglish/thumbnails!)
    if roman.has_devanagari(text):
        font_name, ttf = DEVANAGARI_FONT
    else:
        if not roman.drawable(text):
            text = roman.to_roman(text)
        font_name, ttf = "Poppins ExtraBold", "Poppins-ExtraBold.ttf"
        if hook_style in ("pill", "yellow", "red"):
            text = text.upper()
    fm = _get_font(ttf)
    max_w = int(W * 0.84)
    size = int(round(78 * (W / 1080.0) * scale))

    toks = text.split()
    lines = [text]
    if len(toks) >= 3 and fm.width(text, size) > max_w * 0.88:
        best_split, best_w = 1, 1e9
        for k in range(1, len(toks)):
            l1, l2 = " ".join(toks[:k]), " ".join(toks[k:])
            wmax = max(fm.width(l1, size), fm.width(l2, size))
            if wmax < best_w:
                best_w, best_split = wmax, k
        lines = [" ".join(toks[:best_split]), " ".join(toks[best_split:])]

    while size > 38 and max(fm.width(ln, size) for ln in lines) > max_w:
        size -= 3

    pad_x = int(round(34 * (W / 1080.0)))
    pad_y = int(round(18 * (W / 1080.0)))
    line_h = int(round(size * 1.18))
    total_h = line_h * len(lines)
    top_y = max(int(H * 0.06), min(int(H * 0.72), hook_y - total_h // 2))

    evs: list[str] = []
    t0, t1 = _t(0.0), _t(hook_end)
    if hs["box"] and hs["bg"]:
        box_w = max(fm.width(ln, size) for ln in lines) + pad_x * 2
        x0 = (W - box_w) / 2.0
        x1 = (W + box_w) / 2.0
        y0 = top_y - pad_y
        y1 = top_y + total_h + pad_y
        alpha = "33" if hook_style == "dark" else "00"
        path = _round_rect_path(x0, y0, x1, y1, hs["radius"] * (W / 1080.0))
        evs.append(
            f"Dialogue: 3,{t0},{t1},Hook,,0,0,0,,"
            f"{{\\an7\\pos(0,0)\\p1\\bord0\\shad0\\1c&H{hs['bg']}&\\1a&H{alpha}&\\fad(140,220)}}{path}{{\\p0}}"
        )

    for idx, ln in enumerate(lines):
        cy = top_y + idx * line_h + line_h / 2.0 - fm.cap_shift(size)
        bord = hs["ow"]
        evs.append(
            f"Dialogue: 4,{t0},{t1},Hook,,0,0,0,,"
            f"{{\\fn{font_name}\\fs{size}\\b1\\an5\\pos({W/2:.1f},{cy:.1f})\\1c&H{hs['fg']}&"
            f"\\3c&H{hs['out']}&\\bord{bord}\\shad{2 if not hs['box'] else 0}\\fad(140,220)}}{ln}"
        )
    return evs


def build_ass(
    words: list[dict],
    style: str = "bounce",
    wpl: int | None = None,
    y_margin: int = 440,
    font_scale: float = 1.0,
    lang: str = "en",
    hook: str | None = None,
    hook_end: float = 3.2,
    W: int = 1080,
    H: int = 1920,
    hook_style: str = "pill",
    hook_y: int | None = None,
    highlight_words: list[str] | None = None,
    layout: str = "auto",
    keyword_titles: list[dict] | None = None,
) -> str:
    """Generate pixel-accurate ASS subtitle script with zero-jitter word-pop + vector hook banner + zero tofu boxes."""
    st = PRESETS.get(style, PRESETS["bounce"])
    use_wpl = int(wpl or st["wpl"])
    scale_k = W / 1080.0
    strong_set = {re.sub(r"[^\w]+", "", w).lower() for w in (highlight_words or []) if w}

    # Inspect ALL words (never just words[:25]!) for Devanagari so mixed Hinglish NEVER renders tofu boxes!
    all_text = " ".join(str(w.get("w", "")) for w in (words or []))
    is_indic = roman.has_devanagari(all_text)
    if is_indic:
        font_name, ttf = DEVANAGARI_FONT
    else:
        font_name, ttf = st["font"], st["ttf"]
    fm = _get_font(ttf)

    base_size = int(round(st["size"] * font_scale * scale_k))
    if layout in ("gameplay_reference", "gameplay"):
        base_size = max(int(round(62 * scale_k)), min(int(round(112 * scale_k)), int(round(base_size * 0.78))))
        ow = max(3, int(round(st["ow"] * 0.75 * scale_k)))
    else:
        ow = int(round(st["ow"] * scale_k))
    shad = int(round(st["shadow"] * scale_k))
    # Safe-Zone clamp: Both split AND panel place captions cleanly on the center seam;
    # normal 9:16 clamps bottom margin to >= 360px so captions are NEVER covered by TikTok/Reels/Shorts UI buttons!
    safe_y_margin = max(360, int(y_margin))
    cy_default = int(H * 0.50) if layout in ("split", "panel") else int(H - safe_y_margin * scale_k)
    cy_default = max(int(H * 0.18), min(int(H * 0.80), cy_default))
    if layout in ("gameplay_reference", "gameplay"):
        # Anchored in the upper portion of gameplay (y=788), below top facecam & clear of all in-game HUDs/cars
        cy_default = int(round(H * 788 / 1920))

    head = (
        f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,"
        "StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
        f"Style: Default,{font_name},{base_size},&H00{st['pri']},&H00{st['active']},&H00{st['out']},&H80000000,"
        f"-1,0,0,0,100,100,0,0,1,{ow},{shad},5,40,40,40,1\n"
        f"Style: Hook,{font_name},{int(72 * scale_k)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,"
        f"-1,0,0,0,100,100,0,0,1,0,0,5,40,40,40,1\n"
        f"Style: Keyword,Archivo Black,{int(134 * scale_k)},&H001F5AFF,&H001F5AFF,&H00000000,&H60000000,"
        f"-1,0,0,0,100,100,0,0,1,{int(5 * scale_k)},{int(4 * scale_k)},5,40,40,40,1\n\n"
        "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n"
    )

    events: list[str] = []

    # 1. Hook Banner (first ~3.2s, face-safe Y)
    if hook and _esc(hook):
        if hook_y is not None:
            hy = hook_y
        elif layout in ("gameplay_reference", "gameplay"):
            hy = int(H * 530 / 1920)  # Anchored cleanly below top facecam, never straddling the seam
        elif layout in ("split", "panel"):
            hy = int(H * 0.095)
        else:
            hy = int(H * 0.20)
        events.extend(_hook_events(hook, hook_style, hook_end, hy, W, H, lang, scale=min(1.15, max(0.85, font_scale))))

    # 2. Pro-Mode Kinetic Keyword Titles (validated safely against non-numeric LLM fields!)
    for kw in (keyword_titles or []):
        if not isinstance(kw, dict):
            continue
        kt = _esc(kw.get("text", ""))
        if not kt:
            continue
        try:
            ks = max(0.0, float(kw.get("s", 0.0)))
            ke = max(ks + 0.5, float(kw.get("e", ks + 1.8)))
        except (TypeError, ValueError):
            continue
        if not roman.drawable(kt) and not roman.has_devanagari(kt):
            kt = roman.to_roman(kt)
        kt_font = f"\\fn{DEVANAGARI_FONT[0]}" if roman.has_devanagari(kt) else ""
        kt_disp = kt if roman.has_devanagari(kt) else kt.upper()
        ky = int(H * 0.18)
        events.append(
            f"Dialogue: 5,{_t(ks)},{_t(ke)},Keyword,,0,0,0,,"
            f"{{{kt_font}\\an5\\pos({W/2:.1f},{ky})\\fscx114\\fscy114\\t(0,130,\\fscx100\\fscy100)\\fad(50,160)}}{kt_disp}"
        )

    # 3. Word-Level Animated Captions
    ws = clean_words(words)
    if not ws:
        return head + "\n".join(events) + "\n"

    max_chars = 14 if use_wpl <= 2 else 22
    gs = group_words(ws, use_wpl, max_chars=max_chars)
    cap_max_w = W * 0.88

    for gi, g in enumerate(gs):
        g_start = g[0]["s"]
        g_end = max(g[-1]["e"] + TAIL, g[-1]["s"] + 0.08)
        if gi + 1 < len(gs):
            next_grp_s = gs[gi + 1][0]["s"]
            if next_grp_s > g_start + 0.05:
                g_end = min(g_end, next_grp_s)

        texts = [re.sub(r"[.,;:]+$", "", w["w"]) or w["w"] for w in g]
        # Guarantee zero tofu boxes: transliterate any non-Latin non-Devanagari tokens (e.g. Urdu/Arabic/Cyrillic)
        if not is_indic:
            texts = [roman.to_roman(tx) if not roman.drawable(tx) else tx for tx in texts]
        if st["upper"] and not is_indic:
            texts = [t.upper() for t in texts]

        # Devanagari full-line rendering (keeps ligatures intact & avoids inline \fscx horizontal line jitter!)
        if is_indic:
            size = base_size
            full = " ".join(texts)
            while size > int(38 * scale_k) and fm.width(full, size) > cap_max_w:
                size -= 3
            for j, cur in enumerate(g):
                s = cur["s"]
                e = min(g[j + 1]["s"], g_end) if j + 1 < len(g) else g_end
                if e <= s + 0.01:
                    continue
                parts = []
                for k, tx in enumerate(texts):
                    if k == j:
                        parts.append(f"{{\\1c&H{st['active']}&}}{tx}{{\\1c&H{st['pri']}&}}")
                    else:
                        parts.append(tx)
                events.append(f"Dialogue: 1,{_t(s)},{_t(e)},Default,,0,0,0,,{{\\fs{size}\\an5\\pos({W/2:.1f},{cy_default})}}{' '.join(parts)}")
            continue

        # Pixel-exact Latin/Hinglish zero-jitter 3-state per-word positioning!
        size = base_size
        space_gap = lambda sz: max(int(22 * scale_k), int(fm.width(" ", sz) + (2 * ow + 14 * scale_k) * (sz / max(1, base_size))))
        while size > int(36 * scale_k):
            total_w = sum(fm.width(tx, size) for tx in texts) + space_gap(size) * max(0, len(texts) - 1)
            if total_w <= cap_max_w:
                break
            size -= 3

        wds = [fm.width(tx, size) for tx in texts]
        gap = space_gap(size)
        total_w = sum(wds) + gap * max(0, len(texts) - 1)
        x = (W - total_w) / 2.0
        cy = cy_default - fm.cap_shift(size)
        mode = st["mode"]
        pill_fg = "0E1014" if _bgr_luma(st["active"]) > 0.58 else "FFFFFF"

        for j, (cur, tx, wd) in enumerate(zip(g, texts, wds)):
            cx = x + wd / 2.0
            x += wd + gap
            a = cur["s"]
            # Clamp active end cleanly to min(next_word_start, g_end) so words NEVER overlap!
            next_s = g[j + 1]["s"] if j + 1 < len(g) else g_end
            b = min(next_s, g_end)
            if b <= a + 0.01:
                b = min(a + 0.05, g_end)
            if b <= a:
                continue

            clean_key = re.sub(r"[^\w]+", "", cur["w"]).lower()
            base_col = st["strong"] if clean_key in strong_set else st["pri"]
            pop = max(104, min(st["pop"], 100 + int(2200 * scale_k / max(wd, 1.0))))

            # 1) Waiting state [g_start, a]
            if mode != "reveal" and a > g_start + 0.01:
                events.append(
                    f"Dialogue: 1,{_t(g_start)},{_t(a)},Default,,0,0,0,,"
                    f"{{\\fs{size}\\an5\\pos({cx:.1f},{cy:.1f})\\1c&H{base_col}&}}{tx}"
                )

            # 2) Active spoken state [a, b]
            if mode == "pill":
                pad_px = (18 + wd * (pop - 100) / 200.0) * scale_k
                px0, px1 = cx - wd / 2.0 - pad_px, cx + wd / 2.0 + pad_px
                py0, py1 = cy_default - size * 0.56, cy_default + size * 0.56
                rpath = _round_rect_path(px0, py0, px1, py1, 18 * scale_k)
                events.append(
                    f"Dialogue: 1,{_t(a)},{_t(b)},Default,,0,0,0,,"
                    f"{{\\an7\\pos(0,0)\\p1\\bord0\\shad0\\1c&H{st['active']}&}}{rpath}{{\\p0}}"
                )
                events.append(
                    f"Dialogue: 2,{_t(a)},{_t(b)},Default,,0,0,0,,"
                    f"{{\\fs{size}\\an5\\pos({cx:.1f},{cy:.1f})\\bord0\\shad0\\1c&H{pill_fg}&"
                    f"\\fscx95\\fscy95\\t(0,85,\\fscx{pop}\\fscy{pop})}}{tx}"
                )
            else:
                events.append(
                    f"Dialogue: 2,{_t(a)},{_t(b)},Default,,0,0,0,,"
                    f"{{\\fs{size}\\an5\\pos({cx:.1f},{cy:.1f})\\1c&H{st['active']}&"
                    f"\\fscx92\\fscy92\\t(0,85,\\fscx{pop}\\fscy{pop})\\t(85,190,\\fscx{max(100, pop - 4)}\\fscy{max(100, pop - 4)})}}{tx}"
                )

            # 3) Settled state [b, g_end]
            if g_end > b + 0.01:
                events.append(
                    f"Dialogue: 1,{_t(b)},{_t(g_end)},Default,,0,0,0,,"
                    f"{{\\fs{size}\\an5\\pos({cx:.1f},{cy:.1f})\\1c&H{base_col}&"
                    f"\\fscx{max(100, pop - 4)}\\fscy{max(100, pop - 4)}\\t(0,85,\\fscx100\\fscy100)}}{tx}"
                )

    return head + "\n".join(events) + "\n"
