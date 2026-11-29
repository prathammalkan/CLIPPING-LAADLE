"""Windows-safe FFmpeg helpers, GTX 1650 TU117 NVENC calibration, rotation-safe ffprobe, security validators & audio mastering."""
from __future__ import annotations
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parents[2]
FONTS_DIR = ROOT_DIR / "assets" / "fonts"
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
_raw_data_dir = (os.getenv("DATA_DIR") or "").strip()
if _raw_data_dir:
    _dp = Path(_raw_data_dir)
    DATA = (_dp if _dp.is_absolute() else ROOT_DIR / _dp).resolve()
else:
    DATA = (ROOT_DIR / "data").resolve()

QUALITY = {
    # name: (W, H, x264_preset, crf, nvenc_preset, nvenc_cq)
    "turbo":    (720,  1280, "ultrafast", 25, "p1", 28),
    "balanced": (1080, 1920, "veryfast",  21, "p4", 24),
    "max":      (1080, 1920, "medium",    18, "p5", 20),
}

# Append aresample=48000 after loudnorm so downstream amix never runs at loudnorm's internal 192kHz; add vocal clarity EQ
LOUDNORM_FILTER = "highpass=f=90,equalizer=f=3200:width_type=q:width=1.2:g=3.5,loudnorm=I=-14:TP=-1.0:LRA=11,aresample=48000"
METADATA_SCRUB = ["-map_metadata", "-1", "-map_chapters", "-1", "-map_metadata:s:v", "-1", "-map_metadata:s:a", "-1"]

_nvenc_lock = threading.Lock()
_nvenc_ok: bool | None = None
_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,48}$")


def safe_id(val: str, name: str = "id") -> str:
    """Validate an identifier against path traversal (alphanumeric, _, - only)."""
    s = str(val or "").strip()
    if not _ID_RE.match(s):
        raise ValueError(f"Invalid {name}: {s[:40]!r}")
    return s


def safe_data_path(rel_path: str) -> Path:
    """Resolve a user-supplied relative media path and guarantee it lives strictly under DATA."""
    clean = str(rel_path or "").split("?")[0].lstrip("/")
    if clean.startswith("api/neon/media/"):
        clean = "neon_jobs/" + clean[len("api/neon/media/"):].lstrip("/")
    elif clean.startswith("media/"):
        clean = clean[len("media/"):].lstrip("/")
    if not clean:
        raise ValueError("Empty data path")
    p = (DATA / clean).resolve()
    try:
        p.relative_to(DATA)
    except ValueError as e:
        raise ValueError("Path escapes data directory") from e
    if p == DATA:
        raise ValueError("Path points to root data directory")
    return p


def validate_url(url: str) -> str:
    """Validate http/https URL and block yt-dlp option injection (e.g. leading '-')."""
    u = str(url or "").strip()
    if not u or u.startswith("-"):
        raise ValueError("Invalid URL")
    parsed = urlparse(u)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Only http:// or https:// URLs are allowed (got {u[:60]!r})")
    return u


def _nvenc_flags(preset: str, cq: int) -> list[str]:
    """GTX 1650 TU117 (Volta NVENC) compatible flags: avoids -temporal-aq 1 / -tune hq driver traps."""
    return [
        "-c:v", "h264_nvenc",
        "-preset", preset,
        "-rc", "vbr",
        "-cq", str(cq),
        "-b:v", "8M" if preset == "p4" else "0",
        "-spatial-aq", "1",
        "-pix_fmt", "yuv420p",
    ]


def nvenc_available() -> bool:
    """Probe h264_nvenc once with exact runtime flags at 256x256 and cache thread-safely."""
    global _nvenc_ok
    if os.getenv("USE_NVENC", "1") == "0":
        return False
    with _nvenc_lock:
        if _nvenc_ok is not None:
            return _nvenc_ok
        try:
            r = subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-v", "error",
                    "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.1",
                    *_nvenc_flags("p3", 24),
                    "-f", "null", "-",
                ],
                capture_output=True, timeout=12,
            )
            _nvenc_ok = r.returncode == 0
        except Exception:
            _nvenc_ok = False
        return _nvenc_ok


def video_encoder_args(quality: str = "balanced", force_cpu: bool = False) -> list[str]:
    """Return calibrated NVENC or libx264 encoder flags."""
    _, _, preset, crf, nv_preset, nv_cq = QUALITY.get(quality, QUALITY["balanced"])
    if not force_cpu and nvenc_available():
        return _nvenc_flags(nv_preset, nv_cq)
    return [
        "-c:v", "libx264",
        "-preset", preset,
        "-crf", str(crf),
        "-threads", "0",
        "-pix_fmt", "yuv420p",
    ]


def quality_dims(quality: str = "balanced") -> tuple[int, int]:
    w, h = QUALITY.get(quality, QUALITY["balanced"])[:2]
    return w, h


def ffprobe_duration(path: str | Path) -> float:
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=20,
        )
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def ffprobe_dims(path: str | Path) -> tuple[int, int]:
    """Return display (width, height) respecting smartphone ±90°/270° rotation metadata."""
    try:
        r = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=width,height:stream_tags=rotate:stream_side_data=rotation",
                "-of", "json", str(path),
            ],
            capture_output=True, text=True, timeout=20,
        )
        data = json.loads(r.stdout or "{}")
        streams = data.get("streams") or []
        if not streams:
            return 1920, 1080
        st = streams[0]
        w = int(st.get("width") or 1920)
        h = int(st.get("height") or 1080)
        rot = 0
        tags = st.get("tags") or {}
        if "rotate" in tags:
            try:
                rot = int(float(tags["rotate"]))
            except Exception:
                pass
        for sd in st.get("side_data_list") or []:
            if "rotation" in sd:
                try:
                    rot = int(float(sd["rotation"]))
                except Exception:
                    pass
        if abs(rot) % 180 == 90:
            w, h = h, w
        return max(2, w), max(2, h)
    except Exception:
        return 1920, 1080


def has_audio(path: str | Path) -> bool:
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
             "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=20,
        )
        return bool(r.stdout.strip())
    except Exception:
        return False


@contextmanager
def ffmpeg_workdir(stage_fonts: bool = True):
    """Short temp directory for FFmpeg cwd so relative ass= and sendcmd= paths never break on Windows."""
    work = Path(tempfile.mkdtemp(prefix="cf_"))
    try:
        if stage_fonts and FONTS_DIR.exists():
            fdir = work / "f"
            fdir.mkdir(exist_ok=True)
            for font in FONTS_DIR.glob("*.ttf"):
                shutil.copy2(font, fdir / font.name)
        yield work
    finally:
        shutil.rmtree(work, ignore_errors=True)


_NVENC_ERR_HINTS = ("nvenc", "cuda", "nvcuda", "cap_exceeded", "out of memory", "incompatible client", "cannot load", "openencodesession")


def run_ffmpeg_with_fallback(
    build_cmd,
    quality: str = "balanced",
    cwd: str | Path | None = None,
    timeout: int = 600,
) -> subprocess.CompletedProcess:
    """Run an FFmpeg command built by build_cmd(enc_args); falls back to libx264 ONLY on NVENC/encoder failure."""
    global _nvenc_ok
    enc_args = video_encoder_args(quality, force_cpu=False)
    cmd = build_cmd(enc_args)
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, timeout=timeout)
    if r.returncode != 0 and "h264_nvenc" in enc_args:
        err_low = (r.stderr or b"").decode("utf-8", "replace").lower()
        # Only fall back on actual NVENC/GPU errors, not filtergraph syntax bugs
        if any(h in err_low for h in _NVENC_ERR_HINTS) or "error initializing output stream" in err_low:
            if any(h in err_low for h in ("cannot load", "incompatible client", "unsupported device")):
                with _nvenc_lock:
                    _nvenc_ok = False
            cpu_args = video_encoder_args(quality, force_cpu=True)
            cmd = build_cmd(cpu_args)
            r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, timeout=timeout)
    if r.returncode != 0:
        err = (r.stderr or b"").decode("utf-8", "replace")[-700:]
        raise RuntimeError(f"FFmpeg failed (code {r.returncode}): {err}")
    return r
