"""ClipForge Unified Backend API (Gameplay & Viral Clipper + Dual-Engine Motion Studio + AI Script Writer)."""
from __future__ import annotations
import json
import logging
import os
import shutil
import subprocess
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import env_loader

_LOADED_ENV_FILES = env_loader.load_project_env()

from . import (  # noqa: E402
    art_researcher,
    audio_cleaner,
    ffutils,
    llm,
    motion,
    neon_clipper,
    quota,
    script_writer,
    skill_router,
    youtube_publisher,
)

log = logging.getLogger(__name__)
ROOT_DIR = env_loader.ROOT_DIR
DATA = ffutils.DATA
for _sub in ("motion", "captions_lab", "audio_clean", "neon_jobs", "models/kokoro"):
    (DATA / _sub).mkdir(parents=True, exist_ok=True)

app = FastAPI(title="ClipForge Studio")
app.add_middleware(GZipMiddleware, minimum_size=800)

_EXTRA_ORIGINS = [o.strip() for o in (os.getenv("CORS_ORIGINS") or "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:4173",
        "http://localhost:4173",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        *_EXTRA_ORIGINS,
    ],
    allow_origin_regex=r"^https://[a-zA-Z0-9-]+\.(vercel\.app|trycloudflare\.com|ts\.net)$|^http://(192\.168|10\.|172\.(1[6-9]|2\d|3[01]))\.[0-9.]+(:\d+)?$",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(neon_clipper.router)
app.include_router(motion.router)
app.include_router(script_writer.router)
app.include_router(art_researcher.router)
app.include_router(skill_router.router)
app.include_router(audio_cleaner.router)
app.include_router(youtube_publisher.router)

# Compatibility stub for optional external VoiceStudio probe
@app.get("/api/voice/voicestudio/status")
def voicestudio_status_stub():
    vs_url = (os.getenv("VOICESTUDIO_URL") or "").strip()
    vs_key = (os.getenv("VOICESTUDIO_API_KEY") or "").strip()
    hdrs = {"Authorization": f"Bearer {vs_key}"} if vs_key else {}
    if vs_url:
        import httpx
        base = vs_url.rstrip("/")
        for ep in ("/v1/audio/voices", "/api/voices"):
            try:
                r = httpx.get(base + ep, headers=hdrs, timeout=1.5)
                if r.status_code == 200:
                    data = r.json()
                    voices = data if isinstance(data, list) else data.get("voices") or data.get("data") or []
                    return {"ok": True, "status": "online", "voice_count": len(voices), "voices": voices}
            except Exception:
                continue
    return {"ok": False, "status": "offline", "voice_count": 0, "voices": [], "message": "Using built-in Edge-TTS / Kokoro voices"}


KEYS = {
    "GEMINI_API_KEY", "GEMINI_API_KEYS", "GROQ_API_KEY", "GROQ_API_KEYS",
    "LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL", "LLM_FAST_MODEL",
    "STT_BASE_URL", "STT_API_KEY", "STT_MODEL", "WHISPER_MODEL", "WHISPER_DEVICE",
    "ZERO_BILL_MODE", "AUTO_PURGE_CACHE", "CEREBRAS_API_KEY", "MISTRAL_API_KEY", "OPENROUTER_API_KEY",
    "ELEVENLABS_API_KEY", "UPLOAD_POST_API_KEY", "UPLOAD_POST_USER",
    "VOICESTUDIO_URL", "VOICESTUDIO_API_KEY",
    "OMNIROUTE_ENABLED", "OMNIROUTE_URL", "OMNIROUTE_API_KEY", "OMNIROUTE_MODEL",
    "PEXELS_API_KEY", "PIXABAY_API_KEY", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET",
    "SARVAM_API_KEY", "CORS_ORIGINS", "FRONTEND_URL", "YTDLP_COOKIES",
}
SET = DATA / "settings.json"


def _apply_settings_and_env(reload_dotenv: bool = False) -> None:
    global _LOADED_ENV_FILES
    if reload_dotenv:
        _LOADED_ENV_FILES = env_loader.load_project_env(override=True)
    if SET.exists():
        try:
            for k, v in json.loads(SET.read_text(encoding="utf-8")).items():
                if k in KEYS and v and not (os.environ.get(k) or "").strip():
                    os.environ[k] = str(v).strip()
        except Exception:
            pass
    if (os.environ.get("LLM_MODEL") or "").strip() == "gemini-2.5-flash":
        os.environ["LLM_MODEL"] = llm.DEFAULT_GEMINI_MODEL
    if (os.getenv("GROQ_API_KEY") or "").strip() and not (os.getenv("STT_API_KEY") or "").strip():
        os.environ["STT_API_KEY"] = os.environ["GROQ_API_KEY"].strip()
    if not (os.getenv("STT_BASE_URL") or "").strip():
        os.environ["STT_BASE_URL"] = "https://api.groq.com/openai/v1"
    youtube_publisher._ensure_client_secrets_from_env()


_apply_settings_and_env(reload_dotenv=False)
neon_clipper.recover_interrupted_jobs()


@app.get("/api/jobs")
def jobs_summary():
    """Return normalized summary list of Clipper jobs for dashboard stats and recent activity."""
    out = []
    for j in neon_clipper._all_jobs():
        clips = j.get("clips") or []
        first = next((c for c in clips if c.get("poster")), None)
        out.append({
            "id": j.get("id"),
            "url": j.get("url"),
            "status": j.get("status"),
            "created": j.get("created_at") or j.get("created") or 0,
            "error": j.get("error"),
            "clips": len(clips),
            "approved": sum(1 for c in clips if c.get("approved")),
            "poster": first and first.get("poster"),
            "stage": j.get("log_tail") or "",
            "title": j.get("title"),
            "progress": j.get("progress", 0),
        })
    return out


@app.get("/api/download")
def download_media_file(path: str, name: str = ""):
    """Force Content-Disposition: attachment for cross-origin PWA/Vercel MP4 downloads."""
    clean = str(path or "").split("?")[0].strip()
    if clean.startswith("/api/neon/media/"):
        clean = "/media/neon_jobs/" + clean[len("/api/neon/media/"):].lstrip("/")
    try:
        fp = ffutils.safe_data_path(clean)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    if not fp.exists() or not fp.is_file():
        raise HTTPException(404, "File not found")
    dl_name = "".join(ch if ch.isalnum() or ch in " ._-" else "_" for ch in (name or fp.name))[:80] or fp.name
    return FileResponse(str(fp), filename=dl_name, content_disposition_type="attachment")


class Keys(BaseModel):
    keys: dict = {}
    clear: list[str] = []


@app.post("/api/settings")
def settings(b: Keys):
    cur = json.loads(SET.read_text(encoding="utf-8")) if SET.exists() else {}
    for k in (b.clear or []):
        if k in KEYS:
            cur.pop(k, None)
            os.environ.pop(k, None)
    for k, v in (b.keys or {}).items():
        if k not in KEYS:
            continue
        if v == "__CLEAR__":
            cur.pop(k, None)
            os.environ.pop(k, None)
        elif str(v).strip():
            sv = str(v).strip()
            os.environ[k] = sv
            cur[k] = sv
    if cur.get("GROQ_API_KEY") and not cur.get("STT_API_KEY"):
        os.environ["STT_API_KEY"] = cur["GROQ_API_KEY"]
        cur["STT_API_KEY"] = cur["GROQ_API_KEY"]
    if not (os.environ.get("STT_BASE_URL") or "").strip():
        os.environ["STT_BASE_URL"] = "https://api.groq.com/openai/v1"
    SET.write_text(json.dumps(cur, indent=2), encoding="utf-8")
    youtube_publisher._ensure_client_secrets_from_env()
    llm.reset_cache()
    return {"ok": True}


@app.post("/api/settings/reload-env")
def reload_env():
    """Hot-reload .env / .env.local / env.local from disk without restarting the backend."""
    _apply_settings_and_env(reload_dotenv=True)
    llm.reset_cache()
    return {"ok": True, "env_files": _LOADED_ENV_FILES, "health": health()}


def _run(cmd: list[str], t: int = 20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=t)
        txt = (r.stdout or r.stderr or "").strip()
        return r.returncode == 0, txt[:300]
    except Exception as e:
        return False, str(e)


@app.get("/api/selfcheck")
def selfcheck(url: str = ""):
    import httpx
    out = []
    add = lambda name, ok, detail="", fix="": out.append({"name": name, "ok": bool(ok), "detail": detail, "fix": fix})

    add(
        "Environment Config (.env.local / .env)",
        bool(_LOADED_ENV_FILES or SET.exists()),
        f"Loaded: {', '.join(_LOADED_ENV_FILES) if _LOADED_ENV_FILES else 'Settings JSON only'}",
        "Copy .env.example to .env.local and add your free Gemini/Groq keys.",
    )
    ok, v = _run(["ffmpeg", "-version"])
    add("FFmpeg", ok, v.splitlines()[0] if v else "", "Run setup.ps1 / setup.sh to install FFmpeg.")
    add(
        "NVIDIA GPU Hardware Encode (h264_nvenc)",
        ffutils.nvenc_available(),
        "Hardware NVENC active" if ffutils.nvenc_available() else "CPU libx264 fallback (normal on non-NVIDIA PCs)",
        "Check NVIDIA driver or USE_NVENC=1.",
    )
    ok, v = _run(["yt-dlp", "--version"])
    add("yt-dlp", ok, v, "pip install -U yt-dlp[default]")
    ok, v = _run(["deno", "--version"])
    add("Deno JS runtime (YouTube)", ok, v.splitlines()[0] if v else "", "Run setup.ps1 / setup.sh to install Deno.")
    try:
        import yt_dlp_ejs  # noqa: F401
        add("yt-dlp-ejs (YouTube solver)", True, "installed")
    except Exception:
        add("yt-dlp-ejs", False, "missing", "pip install yt-dlp[default]")
    try:
        import mediapipe
        add("MediaPipe Face Detection", True, mediapipe.__version__)
    except Exception as e:
        add("MediaPipe Face Detection", False, str(e)[:120], "Falls back to OpenCV/blurred layout.")

    g_ok, g_detail = llm.test_gemini_live()
    add("Gemini API (Live Generation Test)", g_ok, g_detail, "Check GEMINI_API_KEY in .env.local or Settings.")

    q_keys = quota.get_provider_keys("groq")
    if q_keys:
        base = (os.getenv("STT_BASE_URL") or "https://api.groq.com/openai/v1").rstrip("/")
        ok_cnt = 0
        errs = []
        for _, gkey, klabel in q_keys:
            try:
                r = httpx.get(base + "/models", headers={"Authorization": "Bearer " + gkey}, timeout=10)
                if r.status_code == 200:
                    ok_cnt += 1
                else:
                    errs.append(f"{klabel}: HTTP {r.status_code}")
            except Exception as e:
                errs.append(f"{klabel}: {str(e)[:60]}")
        detail = f"{ok_cnt}/{len(q_keys)} Groq keys valid" + (f" ({'; '.join(errs)})" if errs else "")
        add("Groq Fast STT & Fallback LLM", ok_cnt > 0, detail, "Check Groq keys in .env.local or Settings.")
    else:
        add("Groq Fast STT & Fallback LLM", False, "not set - using local faster-whisper", "Add GROQ_API_KEY in .env.local or Settings for 20x speed.")

    try:
        r = httpx.get(os.getenv("MOTION_URL", "http://127.0.0.1:3000") + "/health", timeout=4).json()
        add(
            "Dual-Engine Motion Service (HyperFrames + Lemo-Core)",
            r.get("ok"),
            f"{r.get('styles', 0)} styles · lemo={'ready' if r.get('lemo') else 'off'} · hf={'ready' if r.get('hf') else 'off'}",
        )
    except Exception:
        add("Dual-Engine Motion Service", False, "not reachable", "Run ./start.ps1 or ./start.sh")

    kokoro_ok = motion.find_kokoro_files() is not None
    add(
        "Offline Kokoro ONNX Voices (Optional)",
        kokoro_ok,
        "Active (Edge-TTS also ready)" if kokoro_ok else "Not downloaded — using Edge-TTS neural voices",
        "Optional: run ./setup.ps1 -WithKokoro",
    )
    add(
        "Demucs Vocal Separation (Optional)",
        audio_cleaner.HAS_DEMUCS,
        "Demucs v4 active" if audio_cleaner.HAS_DEMUCS else "FFmpeg spectral vocal filter active",
        "Optional: pip install -r backend/requirements-optional.txt",
    )

    yt_st = youtube_publisher.youtube_status()
    add("Direct YouTube Shorts Publisher (OAuth2)", yt_st.get("connected", False), yt_st.get("channel_title") or "Not connected", "Connect Google OAuth Client in Settings")

    du = shutil.disk_usage(DATA)
    add("Disk space", du.free > 5e9, f"{du.free / 1e9:.1f} GB free")

    if url:
        try:
            safe_url = ffutils.validate_url(url)
            ok, v = _run([*neon_clipper.ytdlp_base(), "--no-playlist", "--simulate", "--print", "%(title)s (%(duration)ss)", "--", safe_url], 60)
            add("Test video URL", ok, v if ok else neon_clipper.yt_hint(v))
        except ValueError as e:
            add("Test video URL", False, str(e))
    return out


@app.get("/api/quota")
def get_quota():
    return quota.snapshot()


@app.post("/api/quota/reset")
def reset_quota():
    return quota.reset_counters()


@app.get("/api/omniroute/status")
def omniroute_status():
    return llm.omniroute_status()


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "env_files": _LOADED_ENV_FILES,
        "keys": {k: bool((os.getenv(k) or "").strip()) for k in KEYS},
        "key_counts": {
            "gemini": len(quota.get_provider_keys("gemini")),
            "groq": len(quota.get_provider_keys("groq")),
        },
        "stt": "cloud" if (quota.get_provider_keys("groq") or (os.getenv("STT_API_KEY") or "").strip()) else "local",
        "nvenc": ffutils.nvenc_available(),
        "whisper": os.getenv("WHISPER_MODEL", "small"),
        "llm_model": os.getenv("LLM_MODEL", llm.DEFAULT_GEMINI_MODEL),
        "fast_model": os.getenv("LLM_FAST_MODEL", llm.DEFAULT_FAST_MODEL),
        "zero_bill": quota.zero_bill_strict(),
        "auto_purge_cache": quota.auto_purge_enabled(),
        "omniroute_enabled": llm.omniroute_enabled(),
        "omniroute_url": llm.omniroute_url(),
    }


app.mount("/media", StaticFiles(directory=str(DATA)), name="media")

# Optional direct PWA serving on :8000 if frontend/dist is built (single-port production convenience)
_DIST = (ROOT_DIR / "frontend" / "dist").resolve()
if (_DIST / "index.html").exists():
    if (_DIST / "assets").exists():
        app.mount("/assets", StaticFiles(directory=str(_DIST / "assets")), name="pwa_assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_pwa_spa(full_path: str):
        if full_path.startswith(("api/", "media/", "motion/", "docs", "openapi.json")):
            raise HTTPException(404, "Not found")
        cand = (_DIST / full_path).resolve()
        try:
            cand.relative_to(_DIST)
            if full_path and cand.exists() and cand.is_file():
                hdrs = {"Cache-Control": "no-cache"} if cand.name == "sw.js" else None
                return FileResponse(str(cand), headers=hdrs)
        except ValueError:
            pass
        return FileResponse(str(_DIST / "index.html"))
