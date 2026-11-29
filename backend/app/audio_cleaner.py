"""ClipForge Studio Audio Cleaner & Vocal Isolation Engine ($0 Offline).
Integrates:
1. Demucs (Meta AI 4-stem / 2-stem vocal source separation) - strips background music, prevents copyright strikes
2. Broadcast Studio Denoise filter chain (spectral noise removal, AC hum cut, room echo attenuation, voice warmth, -14 LUFS normalization)
3. Direct remuxing back into video files with GPU/CPU stream copy.
"""
from __future__ import annotations
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from . import ffutils

router = APIRouter(prefix="/api/audio", tags=["audio_cleaner"])

DATA = ffutils.DATA
AUDIO_DIR = DATA / "audio_clean"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

HAS_DEMUCS = False
try:
    import demucs  # noqa: F401
    import torch   # noqa: F401
    HAS_DEMUCS = True
except Exception:
    HAS_DEMUCS = False


@router.get("/status")
def get_audio_engine_status():
    """Check availability of Demucs, PyTorch, and FFmpeg audio enhancement filters."""
    return {
        "demucs_available": HAS_DEMUCS,
        "engine": "Demucs v4 (Meta AI) + FFmpeg Broadcast Spectral Filter Chain",
        "studio_denoise_ready": True,
        "vocal_isolation_ready": HAS_DEMUCS,
    }


def studio_denoise_audio(input_media: Path, output_audio: Path) -> Path:
    """Multi-stage studio speech enhancement filter:
    1. highpass=f=80: Cuts mic boom, desk bumping, AC rumble
    2. lowpass=f=12000: Cuts harsh electrical hiss
    3. afftdn=nr=18:nf=-25:tn=1: Adaptive FFT spectral noise reduction
    4. equalizer=f=120:width_type=o:w=1.2:g=2.5: Radio broadcast vocal warmth
    5. equalizer=f=3000:width_type=o:w=1.5:g=3.0: Speech consonant clarity & presence
    6. acompressor=threshold=-18dB:ratio=3:attack=15:release=120: Dynamic range leveling
    7. loudnorm=I=-14:TP=-1.0:LRA=11,aresample=48000: Broadcast loudness normalization
    """
    output_audio.parent.mkdir(parents=True, exist_ok=True)
    filters = [
        "highpass=f=80",
        "lowpass=f=12000",
        "afftdn=nr=18:nf=-25:tn=1",
        "equalizer=f=120:width_type=o:w=1.2:g=2.5",
        "equalizer=f=3000:width_type=o:w=1.5:g=3.0",
        "acompressor=threshold=-18dB:ratio=3:attack=15:release=120",
        "loudnorm=I=-14:TP=-1.0:LRA=11",
        "aresample=48000",
    ]
    filter_str = ",".join(filters)

    cmd = [
        ffutils.FFMPEG,
        "-y",
        "-i", str(input_media),
        "-vn",
        "-af", filter_str,
        "-ar", "48000",
        "-ac", "2",
        "-c:a", "aac",
        "-b:a", "192k",
        str(output_audio),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if res.returncode != 0:
        raise RuntimeError(f"Studio denoise failed: {res.stderr[-300:]}")
    return output_audio


def separate_vocals_demucs(input_media: Path, output_dir: Path) -> Path:
    """Separate vocals from background music/sounds using Demucs (htdemucs).
    Returns path to isolated vocals WAV file.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    py_exe = sys.executable or "python"

    cmd = [
        py_exe,
        "-m", "demucs",
        "--two-stems", "vocals",
        "-n", "htdemucs",
        "-o", str(output_dir),
        str(input_media),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        raise RuntimeError(f"Demucs separation failed: {res.stderr[-300:]}")

    # Demucs puts output under <output_dir>/htdemucs/<input_stem>/vocals.wav
    stem_name = input_media.stem
    candidate = output_dir / "htdemucs" / stem_name / "vocals.wav"
    if not candidate.exists():
        # Search for any vocals.wav in output_dir
        found = list(output_dir.glob("**/vocals.wav"))
        if found:
            candidate = found[0]
        else:
            raise FileNotFoundError(f"Vocal stem was not generated in {output_dir}")

    return candidate


def remux_audio_into_video(video_path: Path, new_audio_path: Path, output_video: Path) -> Path:
    """Mux new audio track with original video track (stream copy video, AAC audio)."""
    output_video.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffutils.FFMPEG,
        "-y",
        "-i", str(video_path),
        "-i", str(new_audio_path),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-movflags", "+faststart",
        str(output_video),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        raise RuntimeError(f"Audio remux failed: {res.stderr[-300:]}")
    return output_video


class EnhanceReq(BaseModel):
    media_path: str  # /media/... relative path under DATA
    remux_video: bool = True


@router.post("/enhance")
def enhance_media_audio(b: EnhanceReq):
    """Apply Studio Denoise (AC hum removal, spectral denoise, warmth EQ, -14 LUFS level)."""
    raw_path = b.media_path.strip()
    if not raw_path:
        raise HTTPException(400, "media_path is required")

    try:
        in_file = ffutils.safe_data_path(raw_path)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    if not in_file.exists() or not in_file.is_file():
        raise HTTPException(404, f"File not found: {raw_path}")
    if not ffutils.has_audio(in_file):
        raise HTTPException(400, "Source media has no audio stream to enhance")

    uid = uuid.uuid4().hex[:6]
    stem = f"{in_file.stem}_{uid}"
    clean_audio_path = AUDIO_DIR / f"{stem}_denoised.aac"
    studio_denoise_audio(in_file, clean_audio_path)

    out_url = f"/media/audio_clean/{clean_audio_path.name}"
    remux_url = None

    if b.remux_video and in_file.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm"):
        clean_video_path = AUDIO_DIR / f"{stem}_enhanced.mp4"
        remux_audio_into_video(in_file, clean_audio_path, clean_video_path)
        remux_url = f"/media/audio_clean/{clean_video_path.name}"

    return {
        "ok": True,
        "engine": "FFmpeg Studio Spectral Denoise + Voice Warmth EQ",
        "audio_url": out_url,
        "video_url": remux_url or out_url,
    }


class IsolateReq(BaseModel):
    media_path: str
    remux_video: bool = True


@router.post("/isolate-vocals")
def isolate_vocals_endpoint(b: IsolateReq):
    """Isolate vocals and remove loud background music/gameplay sounds with Demucs (or FFmpeg spectral fallback)."""
    raw_path = b.media_path.strip()
    if not raw_path:
        raise HTTPException(400, "media_path is required")

    try:
        in_file = ffutils.safe_data_path(raw_path)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    if not in_file.exists() or not in_file.is_file():
        raise HTTPException(404, f"File not found: {raw_path}")
    if not ffutils.has_audio(in_file):
        raise HTTPException(400, "Source media has no audio stream")

    uid = uuid.uuid4().hex[:6]
    stem = f"{in_file.stem}_{uid}"
    target_job_dir = AUDIO_DIR / f"demucs_{stem}"

    try:
        if HAS_DEMUCS:
            vocals_wav = separate_vocals_demucs(in_file, target_job_dir)
            final_audio = AUDIO_DIR / f"{stem}_pure_vocals.wav"
            shutil.copy2(vocals_wav, final_audio)
        else:
            final_audio = AUDIO_DIR / f"{stem}_vocals_fallback.aac"
            cmd = [
                ffutils.FFMPEG, "-y", "-i", str(in_file),
                "-vn",
                "-af", "highpass=f=200,lowpass=f=4000,equalizer=f=1000:t=q:w=1:g=4,loudnorm=I=-14:TP=-1.0:LRA=11,aresample=48000",
                "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(final_audio),
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            if res.returncode != 0:
                raise RuntimeError(f"Vocal isolation fallback failed: {res.stderr[-300:]}")
    finally:
        if target_job_dir.exists():
            shutil.rmtree(target_job_dir, ignore_errors=True)

    remux_url = None
    if b.remux_video and in_file.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm"):
        clean_vid = AUDIO_DIR / f"{stem}_vocals_only.mp4"
        remux_audio_into_video(in_file, final_audio, clean_vid)
        remux_url = f"/media/audio_clean/{clean_vid.name}"

    return {
        "ok": True,
        "engine": "Demucs v4 (Meta AI)" if HAS_DEMUCS else "FFmpeg Center-Vocal Filter",
        "vocals_audio_url": f"/media/audio_clean/{final_audio.name}",
        "video_url": remux_url or f"/media/audio_clean/{final_audio.name}",
    }
