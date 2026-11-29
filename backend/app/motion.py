"""Pillar 2: Dual-Engine Motion Graphics Studio (Brief/Script -> Gemini scenes -> Storyboard ->
Cached Kokoro ONNX / Hindi-safe Edge-TTS + Procedural SFX -> Async HyperFrames & Lemo-Core + Vercel asset proxy)."""
from __future__ import annotations
import asyncio
import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path
import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from .project_format import read_project, write_project
from . import llm, roman, sfx_engine
from .ffutils import DATA, LOUDNORM_FILTER, ffprobe_duration, safe_id

ROOT_DIR = Path(__file__).resolve().parents[2]
HERK_LIB = ROOT_DIR / "extracted" / "herk-edit-kit" / "style-library"
if not HERK_LIB.exists():
    HERK_LIB = ROOT_DIR / ".agents" / "skills" / "herk-edit-kit" / "style-library"

MOTION = os.getenv("MOTION_URL", "http://127.0.0.1:3000")
LEMO_HOME = Path(os.getenv("LEMO_OPUSCAR_HOME", str(Path.home() / "lemo-opuscar")))
router = APIRouter(prefix="/api/motion")

_KOKORO_LOCK = threading.Lock()
_KOKORO_SINGLETON = None
_ASYNC_JOBS: dict[str, dict] = {}


def PROJ(pid: str) -> Path:
    safe_id(pid, "motion_project_id")
    return DATA / "motion" / pid


LANG_NOTE = {
    "hindi_hinglish": "Write 'say' in natural spoken Hindi Devanagari (using Latin spelling ONLY for English tech words like Dark Mode, API, OLED) AND write 'caption' as the exact 1-to-1 Roman Hinglish display line matching the Hindi speech.",
    "hinglish": "Write 'caption' and 'say' in natural conversational Hinglish (Roman script) and also include 'say_tts' in clean Devanagari phonetics so Indian Hindi TTS pronounces Hindi words naturally.",
    "hindi": "All text, 'say', and 'caption' in crisp conversational Hindi (Devanagari).",
    "english": "All text, 'say', and 'caption' in crisp punchy English.",
}
EDGE_VOICES = {
    ("hindi_hinglish", "male"): "hi-IN-MadhurNeural",
    ("hindi_hinglish", "female"): "hi-IN-SwaraNeural",
    ("hinglish", "male"): "hi-IN-MadhurNeural",
    ("hinglish", "female"): "hi-IN-SwaraNeural",
    ("hindi", "male"): "hi-IN-MadhurNeural",
    ("hindi", "female"): "hi-IN-SwaraNeural",
    ("english", "male"): "en-IN-PrabhatNeural",
    ("english", "female"): "en-IN-NeerjaNeural",
}
KOKORO_VOICES = {
    "kokoro_female": "af_heart",
    "kokoro_male": "am_michael",
    "kokoro_warm": "af_bella",
    "kokoro_british": "bm_george",
}


def load(pid: str) -> dict:
    try:
        p = PROJ(pid) / "project.json"
        return read_project(p, "motion") if (p.exists() or p.with_name("clipforge.project.json").exists()) else (_ for _ in ()).throw(HTTPException(404, "Unknown motion project"))
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


def save(pr: dict) -> None:
    d = PROJ(pr["id"])
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / "project.json.tmp"
    tmp.write_text(json.dumps(pr, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, d / "project.json")
    write_project(d, "motion", pr)


def normalize(scenes: list[dict], target: float) -> list[dict]:
    if not scenes:
        return []
    for s in scenes:
        s["dur"] = max(2.0, float(s.get("dur") or 4))
    tot = sum(s["dur"] for s in scenes)
    k = target / tot if tot else 1.0
    for s in scenes:
        s["dur"] = round(max(2.0, s["dur"] * k), 2)
    diff = round(target - sum(s["dur"] for s in scenes), 2)
    scenes[-1]["dur"] = round(max(2.0, scenes[-1]["dur"] + diff), 2)
    for i, s in enumerate(scenes):
        s["id"] = i
    return scenes


def gen_script(brief: str, dur: int, lang: str, tone: str, mode: str = "brief", feedback: str = "", prev: dict | None = None) -> dict:
    n = max(4, min(14, round(dur / 4.2)))
    mode_rule = (
        "The user provided their OWN SCRIPT / GUIDE below. Preserve their exact key points, numbers, facts, and narrative order — "
        "do NOT invent unrelated claims; split it cleanly into punchy choreographed motion-graphic scenes."
        if mode == "script"
        else "Act as Chief Motion Choreographer: research real facts/mechanisms and write an original high-retention motion-graphics reel."
    )
    p = f"""You are the Chief Motion-Graphics Director & Choreographer. {mode_rule}
Input: {brief}
Total length: {dur} seconds across ~{n} varied beats. Tone: {tone}. {LANG_NOTE.get(lang, LANG_NOTE['english'])}
Scene 0 MUST open mid-tension / bold contrast hook (never generic "Aaj hum baat karenge"). Final scene = clear CTA payoff.
Vary `shot_type` across consecutive scenes: "hero_art", "comparison", "diagram_flow" (put `A -> B -> C` in body), "stat_counter", "code_terminal", "timeline", "kinetic_statement", "cta_funnel".
Each scene:
{{"shot_type":"...","kicker":"max 3 words","headline":"3-7 punchy words","body":"optional concise proof or `A -> B -> C` flow (max 15 words)","stat":"hero stat or empty","stamp":"1-2 word Devanagari/impact badge or empty","dur":seconds,"say":"clean Hindi Devanagari speech (or English)","say_tts":"optional Devanagari phonetic speech if `say` is Roman Hinglish","caption":"1-to-1 Hinglish/target display subtitle matching `say`","visual_direction":"9:16 art prompt with ZERO text inside image","camera":"zoom_in|zoom_out|pan_left|pan_right|float","sfx":"thump|whoosh|ding|pop|click|rumble"}}
Durations must sum to {dur}. Keep spoken line ~2.3 words/sec so TTS breathes naturally.
{('Previous script: ' + json.dumps(prev, ensure_ascii=False) + chr(10) + 'Revise with feedback: ' + feedback) if feedback else ''}
Return ONLY valid JSON: {{"title":str,"hook":str,"scenes":[...]}}"""
    r = llm.ask_json(p)
    if not isinstance(r, dict):
        raise RuntimeError("AI returned invalid script JSON")
    scenes = normalize(r.get("scenes") or [], dur)
    for idx, s in enumerate(scenes):
        if lang in ("hindi_hinglish", "hinglish"):
            say_v = str(s.get("say") or "")
            cap_v = str(s.get("caption") or "")
            if not cap_v:
                s["caption"] = roman.to_roman(say_v) if roman.has_devanagari(say_v) else say_v
            elif roman.has_devanagari(cap_v):
                s["caption"] = roman.to_roman(cap_v)
            if roman.has_devanagari(str(s.get("headline") or "")):
                s["headline"] = roman.to_roman(str(s["headline"]))
        s.setdefault("caption", str(s.get("say") or s.get("headline") or ""))
        s.setdefault("visual_prompt", str(s.get("visual_direction") or s.get("headline") or ""))
        s.setdefault("camera_move", str(s.get("camera") or ("zoom_in" if idx % 2 == 0 else "pan_right")))
    r["scenes"] = scenes
    return r


class NewMotion(BaseModel):
    brief: str
    duration: int = 30
    lang: str = "english"
    tone: str = "energetic"
    mode: str = "brief"
    voice: bool = False
    gender: str = "male"
    sfx_on: bool = True


@router.post("/projects")
def create(b: NewMotion):
    pid = uuid.uuid4().hex[:8]
    sc = gen_script(b.brief, b.duration, b.lang, b.tone, mode=b.mode)
    pr = {
        "id": pid, "brief": b.brief, "duration": b.duration, "lang": b.lang, "tone": b.tone,
        "mode": b.mode, "voice": b.voice, "gender": b.gender, "sfx_on": b.sfx_on,
        "status": "script", "script": sc, "created": time.time(), "demos": [], "finals": [],
    }
    save(pr)
    return pr


@router.get("/projects")
def projects():
    out = []
    root = DATA / "motion"
    if root.exists():
        for p in sorted(root.glob("*/project.json"), key=lambda x: -x.stat().st_mtime):
            try:
                x = read_project(p, "motion")
                out.append({
                    "id": x["id"], "brief": x["brief"][:90], "status": x["status"],
                    "duration": x["duration"], "finals": x.get("finals", [])[-1:], "created": x["created"],
                    "niche_id": x.get("niche_id"), "niche_name": x.get("niche_name"),
                    "style": (x.get("style") or {}).get("style"),
                })
            except Exception:
                continue
    return out


@router.get("/projects/{pid}")
def get(pid: str):
    return load(pid)


@router.delete("/projects/{pid}")
def delete_motion(pid: str):
    try:
        d = PROJ(pid)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    shutil.rmtree(d, ignore_errors=True)
    return {"ok": True}


class ScriptBody(BaseModel):
    title: str = ""
    hook: str = ""
    scenes: list


@router.put("/projects/{pid}/script")
def put_script(pid: str, b: ScriptBody):
    pr = load(pid)
    old_hook = (pr.get("script") or {}).get("hook", "")
    pr["script"] = {
        "title": b.title,
        "hook": b.hook or old_hook,
        "scenes": normalize(b.scenes, pr["duration"]),
    }
    pr["status"] = "script"
    save(pr)
    return pr


class Fb(BaseModel):
    feedback: str


@router.post("/projects/{pid}/regenerate")
def regen(pid: str, b: Fb):
    pr = load(pid)
    pr["script"] = gen_script(pr["brief"], pr["duration"], pr["lang"], pr["tone"], pr.get("mode", "brief"), b.feedback, pr["script"])
    pr["status"] = "script"
    save(pr)
    return pr


@router.post("/projects/{pid}/approve")
def approve(pid: str):
    pr = load(pid)
    pr["status"] = "approved"
    save(pr)
    return pr


class VoiceSettingsBody(BaseModel):
    voice: bool = True
    gender: str = "male"


@router.put("/projects/{pid}/voice")
def update_voice(pid: str, b: VoiceSettingsBody):
    pr = load(pid)
    pr["voice"] = b.voice
    pr["gender"] = b.gender
    save(pr)
    return pr


class StyleBody(BaseModel):
    style: str = "kinetic"
    accent: str | None = None
    transition: str = "fade"


def _sty(s: StyleBody) -> dict:
    return {"style": s.style, "accent": s.accent, "transition": s.transition}


@router.get("/styles")
def styles():
    try:
        return httpx.get(MOTION + "/styles", timeout=5).json()
    except Exception:
        raise HTTPException(503, "Motion service is not running on port 3000")


@router.get("/library")
def motion_library(q: str = "", style: str = "all", purpose: str = "all", limit: int = 48):
    """Browse 406 ready-to-render GSAP/HyperFrames motion cards from herk-edit-kit."""
    reg_file = HERK_LIB / "registry.json"
    if not reg_file.exists():
        return {"total": 0, "matched": 0, "styles": [], "cards": []}
    try:
        reg = json.loads(reg_file.read_text(encoding="utf-8"))
    except Exception:
        return {"total": 0, "matched": 0, "styles": [], "cards": []}
    styles = reg.get("styles") or []
    all_cards = []
    purposes = set()
    for st in styles:
        st_id = st.get("id", "")
        for c in st.get("cards") or []:
            purposes.add(c.get("purpose", "general"))
            all_cards.append({
                "id": c.get("id"),
                "style": st_id,
                "style_name": st.get("name", st_id),
                "tier": c.get("tier", "tier1"),
                "purpose": c.get("purpose", "general"),
                "file": c.get("file", ""),
                "slots": c.get("slots") or [],
                "duration": c.get("duration") or {},
                "palette": st.get("palette") or {},
            })
    ql = q.lower().strip()
    filtered = [
        c for c in all_cards
        if (style == "all" or c["style"] == style)
        and (purpose == "all" or c["purpose"] == purpose)
        and (not ql or ql in (f"{c['id']} {c['style']} {c['purpose']} {' '.join(c['slots'])}").lower())
    ]
    return {
        "total": len(all_cards),
        "matched": len(filtered),
        "styles": [{"id": s.get("id"), "name": s.get("name"), "count": len(s.get("cards") or [])} for s in styles],
        "purposes": sorted(purposes),
        "cards": filtered[: max(1, min(120, limit))],
    }


@router.get("/lemo-catalog")
def lemo_catalog():
    try:
        return httpx.get(MOTION + "/lemo-catalog", timeout=5).json()
    except Exception:
        raise HTTPException(503, "Motion service is not running")


@router.get("/lemo-films")
def lemo_films():
    """Discover any custom Lemo-Opuscar rendered MP4 films in ~/lemo-opuscar/films/ so user can open them in Reel Editor!"""
    fdir = LEMO_HOME / "films"
    out = []
    if fdir.exists():
        for mp4 in sorted(fdir.rglob("*.mp4"), key=lambda x: -x.stat().st_mtime)[:25]:
            rel = str(mp4.relative_to(fdir)).replace("\\", "/")
            out.append({
                "name": mp4.parent.name + "/" + mp4.name,
                "rel": rel,
                "size_mb": round(mp4.stat().st_size / 1e6, 2),
                "mtime": mp4.stat().st_mtime,
            })
    return {"films": out, "home": str(LEMO_HOME)}


@router.post("/import-lemo-film")
def import_lemo_film(b: dict):
    """Copy a rendered Lemo-Opuscar film from ~/lemo-opuscar/films/ into DATA/motion/imported/ for Reel Editor."""
    rel = str(b.get("rel") or "").lstrip("/")
    fdir = (LEMO_HOME / "films").resolve()
    src = (fdir / rel).resolve()
    try:
        src.relative_to(fdir)
    except ValueError:
        raise HTTPException(400, "Invalid film path")
    if not src.exists() or src.suffix.lower() != ".mp4":
        raise HTTPException(404, "Film MP4 not found")
    imp_dir = DATA / "motion" / "imported"
    imp_dir.mkdir(parents=True, exist_ok=True)
    dst_name = f"{uuid.uuid4().hex[:8]}_{src.name}"
    shutil.copy2(src, imp_dir / dst_name)
    return {"file": f"/media/motion/imported/{dst_name}", "title": src.parent.name}


@router.get("/assets/{asset_path:path}")
def motion_asset_proxy(asset_path: str):
    """Proxy Motion service static assets (gsap.min.js, fonts/*.ttf) through FastAPI so Vercel single-tunnel previews work!"""
    clean = asset_path.lstrip("/")
    if ".." in clean or not (clean == "gsap.min.js" or clean.startswith("fonts/")):
        raise HTTPException(400, "Invalid asset path")
    try:
        r = httpx.get(f"{MOTION}/{clean}", timeout=10)
        if r.status_code != 200:
            raise HTTPException(r.status_code, "Asset not found")
        ctype = r.headers.get("content-type", "application/octet-stream")
        return Response(content=r.content, media_type=ctype, headers={"Cache-Control": "public, max-age=86400"})
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "Motion service not reachable")


def _compose_project(pr: dict, script_override: dict | None = None) -> dict:
    sc = json.loads(json.dumps(script_override if script_override is not None else (pr.get("script") or {})))
    sc.setdefault("cta_keyword", pr.get("cta_keyword") or "")
    sc.setdefault("brand_handle", pr.get("brand_handle") or "")
    sc.setdefault("niche_name", pr.get("niche_name") or "")
    return sc


@router.post("/projects/{pid}/preview-html")
def preview(pid: str, s: StyleBody):
    pr = load(pid)
    try:
        return {"html": httpx.post(MOTION + "/compose", json={"project": _compose_project(pr), "style": _sty(s)}, timeout=10).text}
    except Exception:
        raise HTTPException(503, "Motion service is not running")


@router.post("/projects/{pid}/storyboard")
def storyboard(pid: str, s: StyleBody):
    pr = load(pid)
    try:
        r = httpx.post(MOTION + "/storyboard", json={"pid": pid, "project": _compose_project(pr), "style": _sty(s)}, timeout=60)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        raise HTTPException(503, f"Storyboard failed: {str(e)[:180]}")


def _start(pid: str, payload: dict) -> str:
    r = httpx.post(MOTION + "/render", json={"pid": pid, **payload}, timeout=20)
    r.raise_for_status()
    return r.json()["id"]


@router.post("/projects/{pid}/demo")
def demo(pid: str, s: StyleBody):
    pr = load(pid)
    try:
        jid = _start(pid, {"mode": "demo", "maxSeconds": 6, "project": _compose_project(pr), "style": _sty(s)})
    except Exception:
        raise HTTPException(503, "Motion service is not running")
    pr["status"] = "demo"
    pr["style"] = _sty(s)
    save(pr)
    return {"job": jid}


def find_kokoro_files() -> tuple[Path, Path] | None:
    """Find Kokoro ONNX model weights in DATA/models/kokoro or LEMO_HOME/core/tts."""
    for base in (DATA / "models" / "kokoro", LEMO_HOME / "core" / "tts"):
        onnx_p = base / "kokoro-v1.0.onnx"
        voices_p = base / "voices-v1.0.bin"
        if onnx_p.exists() and voices_p.exists():
            return onnx_p, voices_p
    return None


def _ensure_short_espeak_path() -> None:
    """Work around espeak-ng 159-byte path limit on Windows before loading Kokoro."""
    try:
        import espeakng_loader
        espeak_dir = os.path.realpath(espeakng_loader.get_data_path())
        if len(espeak_dir.encode("utf-8")) >= 160:
            short = Path.home() / ".cache" / "clipforge" / "espeak-ng-data"
            short_real = os.path.realpath(short)
            if len(short_real.encode("utf-8")) < 160:
                stamp = short / ".source"
                if not (short.is_dir() and stamp.exists() and stamp.read_text(encoding="utf-8", errors="ignore") == espeak_dir):
                    shutil.rmtree(short, ignore_errors=True)
                    shutil.copytree(espeak_dir, short)
                    stamp.write_text(espeak_dir, encoding="utf-8")
                espeakng_loader.get_data_path = lambda: str(short)
    except Exception:
        pass


def _get_kokoro():
    """Cached singleton Kokoro ONNX runtime (stops reloading 353 MB 10-20x per video!)."""
    global _KOKORO_SINGLETON
    with _KOKORO_LOCK:
        if _KOKORO_SINGLETON is not None:
            return _KOKORO_SINGLETON
        _ensure_short_espeak_path()
        from kokoro_onnx import Kokoro
        found = find_kokoro_files()
        if not found:
            raise RuntimeError("Kokoro ONNX model not found in data/models/kokoro/ or ~/lemo-opuscar/core/tts/")
        _KOKORO_SINGLETON = Kokoro(str(found[0]), str(found[1]))
        return _KOKORO_SINGLETON


def _make_kokoro_scene(text: str, voice_id: str, out_wav: Path, speed: float = 1.0) -> None:
    import soundfile as sf
    k = _get_kokoro()
    with _KOKORO_LOCK:
        samples, sr = k.create(text, voice=voice_id, speed=speed, lang="en-us")
    sf.write(str(out_wav), samples, sr)


def _make_silence_wav(out_wav: Path, dur: float) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
         "-t", f"{max(0.5, dur):.2f}", str(out_wav)],
        check=True, capture_output=True, timeout=20,
    )


def _trim_trailing_silence(src_audio: Path, dst_wav: Path) -> float:
    """Trim trailing dead air cleanly without clipping speech endings, returning exact speech duration."""
    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(src_audio),
                "-af", "areverse,silenceremove=start_periods=1:start_duration=0.04:start_threshold=-45dB,areverse,aresample=48000",
                "-ac", "1", "-ar", "48000", str(dst_wav),
            ],
            check=True, capture_output=True, timeout=25,
        )
        d = ffprobe_duration(dst_wav)
        if d >= 0.2:
            return d
    except Exception:
        pass
    # Fallback: plain 48kHz copy
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(src_audio), "-ac", "1", "-ar", "48000", str(dst_wav)],
        check=True, capture_output=True, timeout=25,
    )
    return ffprobe_duration(dst_wav)


def _clean_tts_text(text: str) -> str:
    """Strip markdown, stage brackets, emoji glyphs, and excess whitespace that disturb WordBoundary alignment."""
    s = re.sub(r"\[[^\]]{1,24}\]", " ", str(text or ""))
    s = re.sub(r"[*_`~#]+", "", s)
    s = re.sub(r"[\U00010000-\U0010ffff]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _project_caption_words(wb: list[dict], display_text: str, speech_dur: float) -> list[dict]:
    """Project spoken WordBoundary timestamps cleanly onto display tokens (e.g. Devanagari Hindi -> Hinglish captions)."""
    disp_tokens = [tok for tok in str(display_text or "").split() if tok]
    if not disp_tokens or speech_dur <= 0.05:
        return []
    if len(wb) == len(disp_tokens) and wb:
        return [
            {"w": tok, "s": round(float(wb[k]["s"]), 3), "e": round(max(float(wb[k]["s"]) + 0.05, float(wb[k]["e"])), 3)}
            for k, tok in enumerate(disp_tokens)
        ]
    t0 = float(wb[0]["s"]) if wb else 0.0
    t1 = float(wb[-1]["e"]) if wb else speech_dur
    span = max(0.25, t1 - t0)
    weights = [max(2, len(re.sub(r"[^\w\u0900-\u097f]", "", tok)) + 1) for tok in disp_tokens]
    total_w = float(sum(weights)) or float(len(disp_tokens))
    out: list[dict] = []
    acc = 0.0
    for tok, wt in zip(disp_tokens, weights):
        s_t = t0 + (acc / total_w) * span
        acc += wt
        e_t = t0 + (acc / total_w) * span
        out.append({"w": tok, "s": round(s_t, 3), "e": round(max(s_t + 0.06, e_t), 3)})
    return out


async def _edge_tts_with_words(text: str, voice: str, out_mp3: Path, rate: str = "+0%") -> list[dict]:
    """Synthesize Edge-TTS audio AND capture exact millisecond WordBoundary timestamps for syllable-locked captions!"""
    import edge_tts
    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words: list[dict] = []
    audio_chunks: list[bytes] = []
    async for chunk in comm.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_chunks.append(chunk["data"])
        elif ctype == "WordBoundary":
            wt = str(chunk.get("text") or "").strip()
            if wt:
                s0 = round(float(chunk["offset"]) / 1e7, 3)
                d0 = max(0.05, round(float(chunk["duration"]) / 1e7, 3))
                words.append({"w": wt, "s": s0, "e": round(s0 + d0, 3)})
    out_mp3.write_bytes(b"".join(audio_chunks))
    return words


def _voicestudio_scene(text: str, voice_id: str, out_wav: Path) -> bool:
    """Synthesize speech via external VoiceStudio /v1/audio/speech endpoint if running."""
    vs_url = (os.getenv("VOICESTUDIO_URL") or "").strip().rstrip("/")
    if not vs_url:
        return False
    vs_key = (os.getenv("VOICESTUDIO_API_KEY") or "").strip()
    hdrs = {"Content-Type": "application/json"}
    if vs_key:
        hdrs["Authorization"] = f"Bearer {vs_key}"
    try:
        r = httpx.post(
            f"{vs_url}/v1/audio/speech",
            headers=hdrs,
            json={"model": "tts-1", "voice": voice_id or "alloy", "input": text, "response_format": "wav"},
            timeout=30,
        )
        if r.status_code == 200 and len(r.content) > 256:
            out_wav.write_bytes(r.content)
            return True
    except Exception:
        pass
    return False


def make_audio_into(pr: dict, scenes: list[dict], out_dir: Path, include_sfx: bool = True, tight_pacing: bool = True) -> tuple[Path | None, list[dict]]:
    """Build voice-over (VoiceStudio -> Kokoro ONNX -> Hindi-safe Edge-TTS with WordBoundary->Hinglish projection) + procedural SFX at -14 LUFS.
    When tight_pacing=True, tightens each spoken scene's duration to actual speech + 0.24s breath (ZERO dead silence!)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_out = None
    gender = str(pr.get("gender") or "male")
    lang = pr.get("lang", "english")
    voice_spec = pr.get("voice_spec") or {}
    base_rate = str(voice_spec.get("rate") or "+4%")
    if not re.fullmatch(r"[+-]\d{1,2}%", base_rate):
        base_rate = "+4%"

    if pr.get("voice"):
        parts = []
        has_deva = any(roman.has_devanagari(str(s.get("say_tts") or s.get("say") or s.get("headline") or "")) for s in scenes)
        vs_voice = gender.split(":", 1)[1] if gender.startswith("voicestudio:") else None
        use_voicestudio = bool(vs_voice and (os.getenv("VOICESTUDIO_URL") or "").strip())
        use_kokoro = (not use_voicestudio) and (gender in KOKORO_VOICES) and (lang == "english") and not has_deva and (find_kokoro_files() is not None)

        edge_gender = "female" if "female" in gender or "warm" in gender else "male"
        if not has_deva and lang == "hinglish":
            # Use Indian English neural prosody when pure Roman text has no Devanagari phonetics so Latin words are never butchered
            edge_voice = EDGE_VOICES[("english", edge_gender)]
        else:
            edge_voice = EDGE_VOICES.get((lang, edge_gender), "hi-IN-MadhurNeural" if has_deva else "en-IN-PrabhatNeural")

        async def _edge_scene(i: int, s: dict, clean_f: Path) -> Path:
            raw_mp3 = out_dir / f"v{i}_raw.mp3"
            text = _clean_tts_text(s.get("say_tts") or s.get("say") or s.get("headline") or "")
            cap_disp = str(s.get("caption") or s.get("say") or s.get("headline") or "").strip()
            if not text or not any(ch.isalnum() for ch in text):
                _make_silence_wav(clean_f, float(s.get("dur") or 2.0))
                s["_speech_dur"] = 0.0
                s["_words"] = []
                s["_caption_words"] = []
                return clean_f
            last_tts_err = None
            for attempt in range(3):
                try:
                    scene_voice = ("hi-IN-SwaraNeural" if edge_gender == "female" else "hi-IN-MadhurNeural") if roman.has_devanagari(text) else edge_voice
                    wb = await _edge_tts_with_words(text, scene_voice, raw_mp3, rate=base_rate)
                    if not raw_mp3.exists() or raw_mp3.stat().st_size < 100:
                        raise RuntimeError("Empty Edge-TTS output")
                    a = _trim_trailing_silence(raw_mp3, clean_f)
                    if a > max(float(s.get("dur") or 4.0) + 2.0, 8.5):
                        pct = min(28, int((a / max(float(s.get("dur") or 4.0), 1.5) - 1) * 100) + 4)
                        wb = await _edge_tts_with_words(text, scene_voice, raw_mp3, rate=f"+{pct}%")
                        a = _trim_trailing_silence(raw_mp3, clean_f)
                    for w in wb:
                        w["s"] = min(w["s"], max(0.0, a - 0.06))
                        w["e"] = min(max(w["e"], w["s"] + 0.05), a)
                    cap_wb = _project_caption_words(wb, cap_disp, a)
                    s["_speech_dur"] = round(a, 3)
                    s["_words"] = cap_wb if cap_wb else wb
                    s["_caption_words"] = cap_wb
                    s["dur"] = round(max(1.25 if tight_pacing else float(s.get("dur") or 2.0), a + 0.24), 2)
                    return clean_f
                except Exception as exc:
                    last_tts_err = exc
                    await asyncio.sleep(0.55 * (attempt + 1))

            _make_silence_wav(clean_f, float(s.get("dur") or 2.0))
            s["_speech_dur"] = 0.0
            s["_tts_error"] = str(last_tts_err)[:120] if last_tts_err else "tts_failed"
            s["_words"] = []
            s["_caption_words"] = []
            return clean_f

        if use_voicestudio:
            for i, s in enumerate(scenes):
                raw_f = out_dir / f"v{i}_raw.wav"
                clean_f = out_dir / f"v{i}.wav"
                text = _clean_tts_text(s.get("say_tts") or s.get("say") or s.get("headline") or "")
                cap_disp = str(s.get("caption") or s.get("say") or s.get("headline") or "").strip()
                if text and any(ch.isalnum() for ch in text) and _voicestudio_scene(text, vs_voice or "alloy", raw_f):
                    a = _trim_trailing_silence(raw_f, clean_f)
                    cap_wb = _project_caption_words([], cap_disp, a)
                    s["_speech_dur"] = round(a, 3)
                    s["_words"] = cap_wb
                    s["_caption_words"] = cap_wb
                    s["dur"] = round(max(1.25 if tight_pacing else float(s.get("dur") or 2.0), a + 0.24), 2)
                else:
                    asyncio.run(_edge_scene(i, s, clean_f))
                parts.append(clean_f)
        elif use_kokoro:
            kv = KOKORO_VOICES[gender]
            for i, s in enumerate(scenes):
                raw_f = out_dir / f"v{i}_raw.wav"
                clean_f = out_dir / f"v{i}.wav"
                text = _clean_tts_text(s.get("say") or s.get("headline") or "")
                cap_disp = str(s.get("caption") or text).strip()
                if not text or not any(ch.isalnum() for ch in text):
                    _make_silence_wav(clean_f, float(s.get("dur") or 2.0))
                    s["_speech_dur"] = 0.0
                    s["_words"] = []
                    s["_caption_words"] = []
                else:
                    _make_kokoro_scene(text, kv, raw_f, speed=1.04)
                    a = _trim_trailing_silence(raw_f, clean_f)
                    if a > max(float(s.get("dur") or 4.0) + 1.8, 7.5):
                        sp = min(1.26, max(1.06, a / max(2.0, float(s.get("dur") or 4.0))))
                        _make_kokoro_scene(text, kv, raw_f, speed=sp)
                        a = _trim_trailing_silence(raw_f, clean_f)
                    cap_wb = _project_caption_words([], cap_disp, a)
                    s["_speech_dur"] = round(a, 3)
                    s["_words"] = cap_wb
                    s["_caption_words"] = cap_wb
                    s["dur"] = round(max(1.25 if tight_pacing else float(s.get("dur") or 2.0), a + 0.24), 2)
                parts.append(clean_f)
        else:
            async def _gen_all():
                sem = asyncio.Semaphore(2)
                async def _bounded(i: int, s: dict) -> Path:
                    async with sem:
                        return await _edge_scene(i, s, out_dir / f"v{i}.wav")
                return await asyncio.gather(*(_bounded(i, s) for i, s in enumerate(scenes)))

            parts.extend(asyncio.run(_gen_all()))

        cmd = ["ffmpeg", "-y", "-v", "error"]
        fc = []
        for i, f in enumerate(parts):
            cmd += ["-i", str(f)]
            fc.append(f"[{i}:a]aresample=48000,apad=whole_dur={scenes[i]['dur']},atrim=duration={scenes[i]['dur']},asetpts=PTS-STARTPTS[a{i}]")
        fc.append("".join(f"[a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[narration]")
        fc.append("anoisesrc=color=pink:amplitude=0.025:sample_rate=48000[room]")
        fc.append("[narration][room]amix=inputs=2:duration=first:normalize=0[o]")
        voice_out = out_dir / "voice.wav"
        subprocess.run(
            cmd + ["-filter_complex", ";".join(fc), "-map", "[o]", "-ar", "48000", "-ac", "2", str(voice_out)],
            check=True, capture_output=True, timeout=180,
        )

    total_dur = sum(float(s["dur"]) for s in scenes)
    sfx_wav = None
    if include_sfx:
        evs = sfx_engine.motion_sfx_events(scenes)
        sfx_wav = sfx_engine.render_sfx_track(evs, total_dur, out_dir / "sfx.wav", master_gain=0.40)

    if voice_out and sfx_wav:
        mixed = out_dir / "master.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(voice_out), "-i", str(sfx_wav),
             "-filter_complex", f"[1:a]volume=0.65[s];[0:a][s]amix=inputs=2:duration=first:normalize=0,{LOUDNORM_FILTER}[o]",
             "-map", "[o]", "-ar", "48000", "-ac", "2", str(mixed)],
            check=True, capture_output=True, timeout=120,
        )
        return mixed, scenes
    if voice_out:
        norm = out_dir / "voice_norm.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(voice_out), "-af", LOUDNORM_FILTER, "-ar", "48000", "-ac", "2", str(norm)],
            check=True, capture_output=True, timeout=120,
        )
        return norm, scenes
    if sfx_wav:
        norm = out_dir / "sfx_norm.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(sfx_wav), "-af", LOUDNORM_FILTER, "-ar", "48000", "-ac", "2", str(norm)],
            check=True, capture_output=True, timeout=120,
        )
        return norm, scenes
    return None, scenes


def make_audio(pr: dict, scenes: list[dict], include_sfx: bool = True) -> tuple[Path | None, list[dict]]:
    return make_audio_into(pr, scenes, PROJ(pr["id"]), include_sfx=include_sfx)


class FinalBody(StyleBody):
    duration: int | None = None
    fps: int = 30
    quality: str = "standard"
    sfx_on: bool = True


@router.post("/projects/{pid}/final")
def final(pid: str, s: FinalBody):
    """Non-blocking async final export: prepares TTS/SFX + launches Motion render in a background thread immediately!"""
    pr = load(pid)
    sc = json.loads(json.dumps(pr["script"]))
    if s.duration and s.duration != pr["duration"]:
        pr["duration"] = s.duration
        sc["scenes"] = normalize(sc["scenes"], s.duration)

    wrap_id = "w_" + uuid.uuid4().hex[:10]
    est_len = round(sum(float(x.get("dur") or 4) for x in sc["scenes"]), 1)
    if len(_ASYNC_JOBS) > 100:
        for old_k in list(_ASYNC_JOBS.keys())[: len(_ASYNC_JOBS) - 80]:
            _ASYNC_JOBS.pop(old_k, None)
    _ASYNC_JOBS[wrap_id] = {"id": wrap_id, "status": "audio", "note": "Preparing voice-over & SFX…", "motion_jid": None}

    def _bg():
        audio = None
        note = ""
        try:
            audio, sc["scenes"] = make_audio(pr, sc["scenes"], include_sfx=s.sfx_on)
            if pr.get("voice") and audio:
                note = f"Voice + SFX synced ({sum(x['dur'] for x in sc['scenes']):.1f}s)"
            elif audio:
                note = "Procedural SFX track mixed"
        except Exception as e:
            note = f"Audio skipped ({str(e)[:90]})"
        try:
            mjid = _start(pid, {
                "mode": "final", "project": _compose_project(pr, sc), "style": _sty(s),
                "fps": s.fps, "quality": s.quality, "audio": str(audio) if audio else None,
            })
            _ASYNC_JOBS[wrap_id]["motion_jid"] = mjid
            _ASYNC_JOBS[wrap_id]["status"] = "rendering"
            _ASYNC_JOBS[wrap_id]["note"] = note
            pr["status"] = "final"
            pr["style"] = _sty(s)
            pr["script"]["scenes"] = sc["scenes"]
            save(pr)
        except Exception as e:
            _ASYNC_JOBS[wrap_id]["status"] = "error"
            _ASYNC_JOBS[wrap_id]["error"] = f"Motion render launch failed: {str(e)[:200]}"

    threading.Thread(target=_bg, daemon=True).start()
    return {"job": wrap_id, "note": "Preparing audio & launching renderer…", "length": est_len}


@router.get("/jobs/{jid}")
def job(jid: str):
    if jid in _ASYNC_JOBS:
        w = _ASYNC_JOBS[jid]
        if w.get("motion_jid"):
            try:
                r = httpx.get(f"{MOTION}/job/{w['motion_jid']}", timeout=5)
                if r.status_code == 404:
                    return {"id": jid, "status": "error", "error": "Motion render job expired or service restarted"}
                mj = r.json()
                if w.get("note") and not mj.get("note"):
                    mj["note"] = w["note"]
                if mj.get("error") and not mj.get("status"):
                    mj["status"] = "error"
                return mj
            except Exception:
                raise HTTPException(503, "Motion service is not running")
        return w
    try:
        r = httpx.get(f"{MOTION}/job/{jid}", timeout=5)
        if r.status_code == 404:
            raise HTTPException(404, "Motion job not found")
        return r.json()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "Motion service is not running")


@router.post("/projects/{pid}/finish")
def finish(pid: str, b: dict):
    pr = load(pid)
    f = b.get("file")
    if f and f not in pr.setdefault("finals", []):
        pr["finals"].append(f)
    save(pr)
    # Permanently remove intermediate voice/SFX WAV caches once final MP4 is saved!
    from . import quota as _quota_mod
    if _quota_mod.auto_purge_enabled():
        d = PROJ(pid)
        for pat in ("v*_raw.*", "v*.wav", "v*.mp3", "voice.wav", "voice_norm.wav", "sfx.wav", "master.wav"):
            for p in d.glob(pat):
                p.unlink(missing_ok=True)
    return pr


@router.get("/doctor")
def doctor():
    try:
        return httpx.get(MOTION + "/doctor", timeout=120).json()
    except Exception:
        raise HTTPException(503, "Motion service is not running")
