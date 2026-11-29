"""NeonClipping Engine - FastAPI router for 9:16 vertical clip generation from YouTube/Twitch/Kick/MP4.
Pipeline: yt-dlp (Deno EJS + Heatmap + json3) -> Groq Cloud / faster-whisper STT ->
          Heatmap + RMS / AI Viral Hook Scoring -> 9:16 Reframe (Timely/Blur/Split/FaceTrack/Crop) +
          12 ASS Caption Presets + Hook Banners + Procedural SFX -> NVENC Export.
"""
from __future__ import annotations
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
import zipfile
from pathlib import Path
from typing import Optional

import httpx
import numpy as np
from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from . import brain, hooks, llm, quota, reframe, roman, sfx_engine
from .captions import build_ass
from .ffutils import (
    DATA,
    FONTS_DIR,
    LOUDNORM_FILTER,
    METADATA_SCRUB,
    ffmpeg_workdir,
    ffprobe_duration,
    has_audio,
    nvenc_available,
    run_ffmpeg_with_fallback,
    safe_id,
    validate_url,
)

ROOT_DIR = Path(__file__).resolve().parents[2]
NEON_DIR = DATA / "neon_jobs"
NEON_DIR.mkdir(parents=True, exist_ok=True)

_sem = threading.Semaphore(int(os.getenv("CLIP_WORKERS", "2") or 2))
_state_lock = threading.RLock()

CAPTION_STYLE_MAP = {
    "timely": "timely",
    "gta": "timely",
    "bounce": "bounce",
    "hormozi": "hormozi",
    "neon": "neon",
    "mrbeast": "mrbeast",
    "impact": "hype",
    "hype": "hype",
    "pill": "pill",
    "oneword": "oneword",
    "clean": "clean",
    "cine": "cine",
    "fire": "fire",
    "ice": "ice",
}

WHISPER_MODEL_MAP = {
    "fast": "small",
    "accurate": "large-v3-turbo",
    "best_hindi": "large-v3",
}

router = APIRouter(prefix="/api/neon", tags=["neon"])


def find_cookies_file() -> Path | None:
    """Locate a valid non-empty yt-dlp cookies.txt file across standard locations."""
    env_val = (os.getenv("YTDLP_COOKIES") or "").strip()
    candidates: list[Path] = []
    if env_val:
        p = Path(env_val)
        candidates.append(p if p.is_absolute() else ROOT_DIR / p)
        candidates.append(DATA / p.name)
    candidates.extend([ROOT_DIR / "cookies.txt", DATA / "cookies.txt"])
    for c in candidates:
        try:
            if c.exists() and c.is_file() and c.stat().st_size > 50:
                return c
        except Exception:
            continue
    return None


def ytdlp_base() -> list[str]:
    """Build portable yt-dlp base args with Deno JS runtime + optional EJS solver + cookies."""
    cmd = [
        "yt-dlp",
        "--no-warnings",
        "--socket-timeout", "30",
        "--extractor-args", "youtube:player_client=android,web",
    ]
    if shutil.which("deno"):
        cmd += ["--js-runtimes", "deno", "--remote-components", "ejs:npm"]
    cookie_path = find_cookies_file()
    if cookie_path:
        cmd += ["--cookies", str(cookie_path)]
    return cmd


def yt_hint(err: str = "") -> str:
    low = (err or "").lower()
    if "sign in" in low or "bot" in low or "cookies" in low:
        return "YouTube blocked anonymous access. Add cookies.txt or verify Deno JS runtime in Settings."
    if "private" in low or "unavailable" in low:
        return "Video is private, deleted, or unavailable in your region."
    return "Check video URL, Deno JS runtime, or YouTube accessibility."


# ---------------------------------------------------------------------------
# Job state helpers
# ---------------------------------------------------------------------------

def _jdir(jid: str) -> Path:
    safe_id(jid, "neon_job_id")
    d = NEON_DIR / jid
    d.mkdir(parents=True, exist_ok=True)
    return d


def _state_path(jid: str) -> Path:
    return NEON_DIR / jid / "state.json"


def _load_state(jid: str) -> dict:
    safe_id(jid, "neon_job_id")
    p = _state_path(jid)
    if not p.exists():
        raise HTTPException(404, "Neon job not found")
    with _state_lock:
        for attempt in range(5):
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except (PermissionError, json.JSONDecodeError):
                time.sleep(0.04 * (attempt + 1))
        return json.loads(p.read_text(encoding="utf-8"))


def _save_state(jid: str, state: dict) -> None:
    p = _state_path(jid)
    data_str = json.dumps(state, ensure_ascii=False, default=str)
    tmp = p.with_name(f"state_{uuid.uuid4().hex[:6]}.tmp")
    with _state_lock:
        try:
            tmp.write_text(data_str, encoding="utf-8")
            for attempt in range(6):
                try:
                    os.replace(tmp, p)
                    return
                except PermissionError:
                    time.sleep(0.05 * (attempt + 1))
            p.write_text(data_str, encoding="utf-8")
        finally:
            tmp.unlink(missing_ok=True)


def _append_log(jid: str, msg: str) -> None:
    log_path = NEON_DIR / jid / "log.txt"
    ts = time.strftime("%H:%M:%S")
    clean = str(msg or "").replace("\r", " ").replace("\n", " ").strip()
    if clean:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] {clean}\n")


def _all_jobs() -> list[dict]:
    jobs = []
    if not NEON_DIR.exists():
        return jobs
    for d in sorted(NEON_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        sp = d / "state.json"
        if sp.exists():
            try:
                jobs.append(json.loads(sp.read_text(encoding="utf-8")))
            except Exception:
                pass
    return jobs


def _cleanup_job_temps(d: Path, purge_source: bool = False) -> None:
    """Remove intermediate audio/chunk/segment temp artifacts safely."""
    for pat in ("audio.wav", "stream_audio.*"):
        for fp in d.glob(pat):
            fp.unlink(missing_ok=True)
    for sub in ("stt_chunks", "whisper_out", "ytsub"):
        shutil.rmtree(d / sub, ignore_errors=True)
    clips_dir = d / "clips"
    if clips_dir.exists():
        for pat in ("src_*", "seg_*", "re_*"):
            for fp in clips_dir.glob(pat):
                fp.unlink(missing_ok=True)
    if purge_source and quota.auto_purge_enabled():
        for sp in d.glob("source.*"):
            sp.unlink(missing_ok=True)


def recover_interrupted_jobs() -> None:
    """Mark jobs interrupted by a previous server restart cleanly as error/recoverable and clean orphan temps."""
    for st in _all_jobs():
        jid = st.get("id")
        if not jid:
            continue
        d = NEON_DIR / jid
        if st.get("status") in ("running", "queued"):
            st["status"] = "error"
            st["error"] = "Interrupted by server restart. Click Retry to resume."
            _save_state(jid, st)
            _cleanup_job_temps(d, purge_source=bool(st.get("url") and not st.get("file_path")))
        elif st.get("status") in ("done", "error"):
            _cleanup_job_temps(d, purge_source=False)


# ---------------------------------------------------------------------------
# Audio extraction, YouTube heatmap & moment detection
# ---------------------------------------------------------------------------

def _extract_audio_wav(video_path: Path, out_wav: Path) -> None:
    if not has_audio(video_path):
        dur = max(1.0, ffprobe_duration(video_path))
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", f"{dur:.2f}", str(out_wav)],
            capture_output=True, timeout=60, check=True,
        )
        return
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(video_path), "-ar", "16000", "-ac", "1", "-f", "wav", str(out_wav)],
        capture_output=True, timeout=300, check=True,
    )


def _compute_rms_energy(wav_path: Path, window_sec: float = 1.0) -> np.ndarray:
    try:
        import wave
        with wave.open(str(wav_path), "rb") as wf:
            sr = wf.getframerate()
            nch = wf.getnchannels()
            sw = wf.getsampwidth()
            frames = wf.readframes(wf.getnframes())
        dtype = np.int16 if sw == 2 else np.int8
        samples = np.frombuffer(frames, dtype=dtype).astype(np.float32)
        if nch > 1:
            samples = samples[::nch]
        win = int(sr * window_sec)
        if win < 1:
            return np.array([])
        n_wins = len(samples) // win
        return np.array([float(np.sqrt(np.mean(samples[i * win:(i + 1) * win] ** 2))) for i in range(n_wins)])
    except Exception:
        return np.array([])


def _fetch_youtube_info_and_heatmap(url: str, log) -> tuple[str | None, list[dict] | None]:
    """Fetch video title + YouTube 'Most Replayed' heatmap curve via yt-dlp without downloading video."""
    try:
        r = subprocess.run(
            [*ytdlp_base(), "--no-playlist", "--dump-json", "--skip-download", "--", url],
            capture_output=True, text=True, timeout=35,
        )
        if r.returncode != 0 or not r.stdout.strip():
            return None, None
        info = json.loads(r.stdout.strip().splitlines()[-1])
        title = info.get("title")
        hm = info.get("heatmap")
        if isinstance(hm, list) and hm:
            log(f"🔥 Extracted YouTube Most-Replayed heatmap ({len(hm)} points)")
            return title, hm
        return title, None
    except Exception:
        return None, None


def _heatmap_curve(heatmap: list[dict] | None, total_dur: float) -> np.ndarray | None:
    if not heatmap or total_dur <= 1:
        return None
    n = max(1, int(total_dur))
    arr = np.zeros(n, dtype=np.float32)
    for seg in heatmap:
        try:
            s = max(0, int(float(seg.get("start_time", 0))))
            e = min(n, int(float(seg.get("end_time", s + 1))) + 1)
            val = float(seg.get("value", 0.0))
            if e > s:
                arr[s:e] = np.maximum(arr[s:e], val)
        except Exception:
            continue
    mx = float(np.max(arr))
    return (arr / mx) if mx > 0 else None


def _snap_to_sentences(start: float, end: float, sents: list[dict], min_len: float, max_len: float, total_dur: float) -> tuple[float, float]:
    """Snap clip boundaries cleanly to sentence/clause edges so speech isn't cut mid-word."""
    if not sents:
        return round(start, 2), round(end, 2)
    best_s = start
    for sg in sents:
        if abs(sg["s"] - start) <= 4.0:
            best_s = max(0.0, sg["s"] - 0.12)
            break
    target_e = min(total_dur, best_s + max_len)
    best_e = min(total_dur, max(best_s + min_len, end))
    for sg in sents:
        if best_s + min_len <= sg["e"] <= target_e:
            best_e = sg["e"] + 0.16
    if best_e - best_s < min_len:
        best_e = min(total_dur, best_s + min_len)
    return round(best_s, 2), round(min(total_dur, best_e), 2)


def _detect_moments(
    rms: np.ndarray,
    words: list[dict],
    total_dur: float,
    count: int,
    min_len: float,
    max_len: float,
    window_sec: float = 1.0,
    heatmap: list[dict] | None = None,
    sents: list[dict] | None = None,
) -> list[dict]:
    """Score windows using RMS energy + word density + YouTube Most-Replayed heatmap + sentence snapping."""
    clip_dur = min(max_len, max(min_len, (min_len + max_len) / 2))
    n_frames = len(rms)
    if n_frames == 0 or total_dur < min_len:
        moments = []
        spacing = total_dur / max(count, 1)
        for i in range(count):
            s = i * spacing
            e = min(s + clip_dur, total_dur)
            if e - s >= min_len:
                moments.append({"start": round(s, 2), "end": round(e, 2), "score": 0.5})
        return moments

    word_times = [(float(w.get("s", 0)), float(w.get("e", 0))) for w in words]
    hm_arr = _heatmap_curve(heatmap, total_dur)
    rms_max = float(np.max(rms)) if len(rms) and np.max(rms) > 0 else 1.0

    scores = []
    n_clip_frames = max(1, int(clip_dur / window_sec))
    step_win = max(1, int(clip_dur * 0.35 / window_sec))
    i = 0
    while i + n_clip_frames <= n_frames:
        s_sec = i * window_sec
        e_sec = s_sec + clip_dur
        if e_sec > total_dur:
            break
        rms_norm = float(np.mean(rms[i:i + n_clip_frames])) / rms_max
        wcount = sum(1 for ws, we in word_times if ws >= s_sec and we <= e_sec)
        density_norm = min(1.0, (wcount / max(1.0, e_sec - s_sec)) / 3.2)
        if hm_arr is not None:
            hs, he = max(0, int(s_sec)), min(len(hm_arr), int(e_sec))
            hm_norm = float(np.max(hm_arr[hs:he])) if he > hs else 0.0
            combined = 0.42 * rms_norm + 0.28 * density_norm + 0.30 * hm_norm
        else:
            combined = 0.58 * rms_norm + 0.42 * density_norm
        scores.append((combined, s_sec, e_sec))
        i += step_win

    if not scores:
        moments = []
        spacing = total_dur / max(count, 1)
        for i in range(count):
            s = i * spacing
            e = min(s + clip_dur, total_dur)
            if e - s >= min_len:
                moments.append({"start": round(s, 2), "end": round(e, 2), "score": 0.5})
        return moments

    max_score = max(s[0] for s in scores) or 1.0
    scores = [(sc / max_score, ss, se) for sc, ss, se in scores]
    scores.sort(key=lambda x: -x[0])

    chosen: list[tuple[float, float, float]] = []
    for sc, ss, se in scores:
        if len(chosen) >= count:
            break
        ss_snap, se_snap = _snap_to_sentences(ss, se, sents or [], min_len, max_len, total_dur)
        overlap = any(not (se_snap <= cs or ss_snap >= ce) for _, cs, ce in chosen)
        if not overlap and (se_snap - ss_snap) >= min_len * 0.8:
            chosen.append((sc, ss_snap, se_snap))

    chosen.sort(key=lambda x: x[1])
    return [{"start": round(ss, 2), "end": round(se, 2), "score": round(sc, 3)} for sc, ss, se in chosen]


# ---------------------------------------------------------------------------
# Whisper transcription (Groq Cloud 216x fast-path -> faster-whisper local fallback)
# ---------------------------------------------------------------------------

_whisper_lock = threading.RLock()
_whisper_cache: dict[str, object] = {}


def _transcribe_groq_cloud(wav_path: Path, total_dur: float, lang: str, log) -> list[dict] | None:
    """Fast 216x real-time Whisper transcription via Groq Cloud API with automatic key/model failover & chunking."""
    pairs = quota.pick_key_model_pairs("groq", ["groq_stt"], audio_sec=total_dur)
    if not pairs:
        return None
    base = (os.getenv("STT_BASE_URL") or "https://api.groq.com/openai/v1").rstrip("/")

    # Convert 16kHz WAV -> compact 48kbps MP3 (1 hour ~ 21.6 MB, well below Groq's 25MB limit)
    mp3_dir = wav_path.parent / "stt_chunks"
    mp3_dir.mkdir(exist_ok=True)
    chunk_sec = 2400  # 40 min chunks (~14MB each at 48kbps)
    chunks: list[tuple[float, Path]] = []
    try:
        if total_dur <= chunk_sec:
            mp3 = mp3_dir / "part_0.mp3"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", str(wav_path), "-ac", "1", "-ar", "16000", "-b:a", "48k", str(mp3)],
                check=True, capture_output=True, timeout=120,
            )
            chunks.append((0.0, mp3))
        else:
            t0 = 0.0
            idx = 0
            while t0 < total_dur:
                mp3 = mp3_dir / f"part_{idx}.mp3"
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-ss", f"{t0:.2f}", "-t", f"{chunk_sec:.2f}", "-i", str(wav_path), "-ac", "1", "-ar", "16000", "-b:a", "48k", str(mp3)],
                    check=True, capture_output=True, timeout=120,
                )
                if mp3.exists() and mp3.stat().st_size > 1000:
                    chunks.append((t0, mp3))
                t0 += chunk_sec
                idx += 1

        if any(mp3_file.stat().st_size > 24 * 1024 * 1024 for _, mp3_file in chunks):
            return None

        lang_hint = None if lang in ("auto", "hinglish") else lang
        for kid, gkey, klabel, mid in pairs:
            all_words: list[dict] = []
            try:
                failed_attempt = False
                for offset_sec, mp3_file in chunks:
                    with open(mp3_file, "rb") as f:
                        data = {"model": mid, "response_format": "verbose_json"}
                        if lang_hint:
                            data["language"] = lang_hint
                        r = httpx.post(
                            f"{base}/audio/transcriptions",
                            headers={"Authorization": f"Bearer {gkey}"},
                            data=data,
                            files=[
                                ("file", (mp3_file.name, f, "audio/mpeg")),
                                ("timestamp_granularities[]", (None, "word")),
                            ],
                            timeout=180,
                        )
                    if r.status_code == 429:
                        quota.mark_cooldown(mid, 65, "429 STT rate-limit", key_id=kid)
                        failed_attempt = True
                        break
                    if r.status_code in (401, 403):
                        quota.mark_cooldown(mid, 3600, f"HTTP {r.status_code} invalid key", key_id=kid)
                        failed_attempt = True
                        break
                    if r.status_code >= 500:
                        quota.mark_cooldown(mid, 90, f"HTTP {r.status_code} server busy", key_id=kid)
                        failed_attempt = True
                        break
                    r.raise_for_status()
                    quota.record_provider_headers("groq", kid, mid, dict(r.headers))
                    payload = r.json()
                    w_list = payload.get("words") or []
                    if w_list:
                        for w in w_list:
                            tok = str(w.get("word") or "").strip()
                            if tok:
                                all_words.append({
                                    "w": tok,
                                    "s": round(float(w.get("start", 0)) + offset_sec, 3),
                                    "e": round(float(w.get("end", 0)) + offset_sec, 3),
                                })
                    else:
                        for seg in payload.get("segments") or []:
                            toks = str(seg.get("text") or "").split()
                            if not toks:
                                continue
                            s0, e0 = float(seg.get("start", 0)) + offset_sec, float(seg.get("end", 0)) + offset_sec
                            step = max(0.05, (e0 - s0) / len(toks))
                            for ti, tok in enumerate(toks):
                                all_words.append({"w": tok, "s": round(s0 + ti * step, 3), "e": round(s0 + (ti + 1) * step, 3)})

                if not failed_attempt:
                    quota.record_stt(mid, total_dur, key_id=kid)
                    log(f"⚡ Groq Cloud Whisper ({mid}, {klabel}) transcribed {len(all_words)} words")
                    return all_words
            except Exception as e:
                log(f"⚠️ Groq STT {klabel}/{mid} failed ({str(e)[:80]}), failing over…")
                continue

        return None
    except Exception as e:
        log(f"⚠️ Groq STT skipped ({str(e)[:90]}), using local Whisper…")
        return None
    finally:
        shutil.rmtree(mp3_dir, ignore_errors=True)


def _transcribe_audio(
    wav_path: Path,
    model_name: str = "small",
    lang: str = "auto",
) -> list[dict]:
    """Transcribe WAV with local faster-whisper thread-safely. Returns list of word dicts {w, s, e}."""
    try:
        from faster_whisper import WhisperModel
        dev_env = (os.getenv("WHISPER_DEVICE") or "auto").strip().lower()
        use_cuda = (dev_env == "cuda") or (dev_env == "auto" and nvenc_available())
        with _whisper_lock:
            if model_name not in _whisper_cache:
                try:
                    _whisper_cache[model_name] = WhisperModel(
                        model_name,
                        device="cuda" if use_cuda else "cpu",
                        compute_type="float16" if use_cuda else "int8",
                    )
                except Exception:
                    _whisper_cache[model_name] = WhisperModel(model_name, device="cpu", compute_type="int8")
            model = _whisper_cache[model_name]

            lang_code = None if lang in ("auto", "hinglish") else lang
            segments, _ = model.transcribe(
                str(wav_path),
                language=lang_code,
                word_timestamps=True,
                vad_filter=True,
                vad_parameters={"min_silence_duration_ms": 500},
            )
            words = []
            for seg in segments:
                if seg.words:
                    for w in seg.words:
                        words.append({"w": w.word.strip(), "s": w.start, "e": w.end})
                else:
                    toks = seg.text.split()
                    step = max(0.05, (seg.end - seg.start) / max(1, len(toks)))
                    for i, tok in enumerate(toks):
                        words.append({"w": tok.strip(), "s": seg.start + i * step, "e": seg.start + (i + 1) * step})
            return words
    except ImportError:
        return _transcribe_via_cli(wav_path, model_name, lang)
    except Exception as ex:
        raise RuntimeError(f"Transcription failed: {ex}") from ex


def _transcribe_via_cli(wav_path: Path, model: str, lang: str) -> list[dict]:
    out_dir = wav_path.parent / "whisper_out"
    out_dir.mkdir(exist_ok=True)
    try:
        cmd = ["whisper", str(wav_path), "--model", model or "small", "--word_timestamps", "True", "--output_format", "json", "--output_dir", str(out_dir)]
        if lang not in ("auto", "hinglish"):
            cmd += ["--language", lang]
        subprocess.run(cmd, capture_output=True, timeout=600)
        json_out = out_dir / (wav_path.stem + ".json")
        if not json_out.exists():
            return []
        data = json.loads(json_out.read_text(encoding="utf-8"))
        words = []
        for seg in data.get("segments", []):
            for w in seg.get("words", []):
                words.append({"w": w.get("word", "").strip(), "s": w.get("start", seg["start"]), "e": w.get("end", seg["end"])})
            if not seg.get("words"):
                toks = seg.get("text", "").split()
                step = max(0.05, (seg["end"] - seg["start"]) / max(1, len(toks)))
                for i, tok in enumerate(toks):
                    words.append({"w": tok, "s": seg["start"] + i * step, "e": seg["start"] + (i + 1) * step})
        return words
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# FFmpeg renderers: timely / blur / split / face-track / crop + SFX + -14 LUFS
# ---------------------------------------------------------------------------

def _facecam_coords(pos: str, canvas_w: int, fc_w: int, fc_h: int, top_zone: int) -> tuple[int, int]:
    pad = 16
    if pos == "top-left":
        return pad, pad
    if pos == "top-right":
        return canvas_w - fc_w - pad, pad
    if pos == "bottom-left":
        return pad, top_zone - fc_h - pad
    if pos == "bottom-right":
        return canvas_w - fc_w - pad, top_zone - fc_h - pad
    if pos == "bottom-centre":
        return (canvas_w - fc_w) // 2, top_zone - fc_h - pad
    return pad, pad


def _ass_esc(path: Path) -> str:
    return str(path).replace("\\", "/").replace(":", "\\:")


def _run_clip_ffmpeg(
    src: Path, out: Path, vf_video_and_audio: str, duration: float,
    sfx_wav: Path | None, cwd: Path | None, has_src_audio: bool,
    seek_start: float | None = None,
) -> None:
    """Execute FFmpeg render with optional procedural SFX mixing + -14 LUFS audio normalization."""
    seek_args = ["-ss", f"{max(0.0, seek_start):.3f}"] if seek_start and seek_start > 0 else []

    def _build(enc):
        if sfx_wav and sfx_wav.exists() and has_src_audio:
            full_fc = (
                f"{vf_video_and_audio};"
                f"[a]{LOUDNORM_FILTER}[anorm];"
                f"[1:a]aresample=48000,volume=0.85[sfx];"
                f"[anorm][sfx]amix=inputs=2:duration=first:normalize=0[aout]"
            )
            return [
                "ffmpeg", "-y", *seek_args, "-i", str(src), "-i", str(sfx_wav),
                "-filter_complex", full_fc,
                "-map", "[vout]", "-map", "[aout]",
                *enc, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-t", str(duration), *METADATA_SCRUB, "-movflags", "+faststart", str(out),
            ]
        if sfx_wav and sfx_wav.exists() and not has_src_audio:
            full_fc = f"{vf_video_and_audio};[1:a]aresample=48000,volume=0.85,{LOUDNORM_FILTER}[aout]"
            return [
                "ffmpeg", "-y", *seek_args, "-i", str(src), "-i", str(sfx_wav),
                "-filter_complex", full_fc,
                "-map", "[vout]", "-map", "[aout]",
                *enc, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-t", str(duration), *METADATA_SCRUB, "-movflags", "+faststart", str(out),
            ]
        if has_src_audio:
            full_fc = f"{vf_video_and_audio};[a]{LOUDNORM_FILTER}[aout]"
            return [
                "ffmpeg", "-y", *seek_args, "-i", str(src),
                "-filter_complex", full_fc,
                "-map", "[vout]", "-map", "[aout]",
                *enc, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-t", str(duration), *METADATA_SCRUB, "-movflags", "+faststart", str(out),
            ]
        return [
            "ffmpeg", "-y", *seek_args, "-i", str(src),
            "-filter_complex", vf_video_and_audio,
            "-map", "[vout]", "-an",
            *enc, "-t", str(duration), *METADATA_SCRUB, "-movflags", "+faststart", str(out),
        ]

    run_ffmpeg_with_fallback(_build, quality="balanced", cwd=cwd, timeout=600)


def _audio_trim_expr(duration: float, has_src_audio: bool) -> str:
    if not has_src_audio:
        return ""
    return f"[0:a]atrim=duration={duration},asetpts=PTS-STARTPTS,aresample=async=1:first_pts=0[a];"


def _facecam_crop_expr(pos: str) -> str:
    """Resolution-independent FFmpeg facecam crop expression supporting any 480p/720p/1080p/4K video."""
    # Even-safe normalized proportions: ~24% width x ~31% height near corner/bottom-centre
    if pos == "top-left":
        return "crop='trunc(iw*0.24/2)*2':'trunc(ih*0.31/2)*2':'trunc(iw*0.02)':'trunc(ih*0.05)'"
    if pos == "bottom-left":
        return "crop='trunc(iw*0.24/2)*2':'trunc(ih*0.31/2)*2':'trunc(iw*0.02)':'trunc(ih*0.64)'"
    if pos == "bottom-right":
        return "crop='trunc(iw*0.24/2)*2':'trunc(ih*0.31/2)*2':'trunc(iw*0.74)':'trunc(ih*0.64)'"
    if pos == "bottom-centre":
        return "crop='trunc(iw*0.24/2)*2':'trunc(ih*0.31/2)*2':'trunc(iw*0.38)':'trunc(ih*0.64)'"
    return "crop='trunc(iw*0.24/2)*2':'trunc(ih*0.31/2)*2':'trunc(iw*0.74)':'trunc(ih*0.05)'"


def _ass_filter(ass_path: Path, cwd: Path | None) -> str:
    """Use relative filename inside ffmpeg_workdir to avoid Windows C:/ drive-colon & quote escaping bugs."""
    if cwd is not None and ass_path.parent == cwd:
        return f"ass='{ass_path.name}':fontsdir=f"
    return f"ass='{_ass_esc(ass_path)}':fontsdir=f"


def _render_clip_blur(
    src: Path, out: Path, start: float, duration: float,
    ass_path: Path, facecam_pos: str = "none", sfx_wav: Path | None = None, cwd: Path | None = None,
) -> None:
    W, H = 1080, 1920
    gplay_h = 1440
    gplay_y = H - gplay_h
    ass_f = _ass_filter(ass_path, cwd)
    src_aud = has_audio(src)
    aud = _audio_trim_expr(duration, src_aud)

    bg = (
        f"[0:v]trim=duration={duration},setpts=PTS-STARTPTS,"
        f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
        f"boxblur=25:2,eq=brightness=-0.15[bg]"
    )
    gplay = (
        f"[0:v]trim=duration={duration},setpts=PTS-STARTPTS,"
        f"scale={W}:-2:force_original_aspect_ratio=decrease,pad={W}:{gplay_h}:(ow-iw)/2:(oh-ih)/2:black[gplay]"
    )
    if facecam_pos != "none":
        fc_w, fc_h = 360, 360
        fc_x, fc_y = _facecam_coords(facecam_pos, W, fc_w, fc_h, top_zone=gplay_y - 10)
        fc = (
            f"[0:v]trim=duration={duration},setpts=PTS-STARTPTS,"
            f"{_facecam_crop_expr(facecam_pos)},scale={fc_w}:{fc_h}:force_original_aspect_ratio=increase,crop={fc_w}:{fc_h}[fc]"
        )
        vf = f"{aud}{bg};{gplay};{fc};[bg][gplay]overlay=0:{gplay_y}[m1];[m1][fc]overlay={fc_x}:{fc_y}[merged];[merged]{ass_f}[vout]"
    else:
        vf = f"{aud}{bg};{gplay};[bg][gplay]overlay=0:{gplay_y}[merged];[merged]{ass_f}[vout]"
    _run_clip_ffmpeg(src, out, vf, duration, sfx_wav, cwd, src_aud, seek_start=start)


def _render_clip_timely(
    src: Path, out: Path, start: float, duration: float,
    ass_path: Path, facecam_pos: str = "top-right", sfx_wav: Path | None = None, cwd: Path | None = None,
) -> None:
    W, H = 1080, 1920
    top_h = 400
    game_h = 1440
    cam_w = 620
    cam_x = (W - cam_w) // 2
    bw, bh = 270, 480
    ass_f = _ass_filter(ass_path, cwd)
    src_aud = has_audio(src)
    aud = _audio_trim_expr(duration, src_aud)

    bg = (
        f"[0:v]trim=duration={duration},setpts=PTS-STARTPTS,"
        f"scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},"
        f"boxblur=15:4,scale={W}:{H},eq=brightness=-0.08:saturation=1.1,setsar=1[bg]"
    )
    gplay = (
        f"[0:v]trim=duration={duration},setpts=PTS-STARTPTS,"
        f"crop='min(iw,ih*3/4)':ih:(iw-ow)/2:0,scale={W}:{game_h},setsar=1[gplay]"
    )
    if facecam_pos == "none":
        vf = f"{aud}{bg};{gplay};[bg][gplay]overlay=0:{top_h}[merged];[merged]{ass_f}[vout]"
    else:
        cam = (
            f"[0:v]trim=duration={duration},setpts=PTS-STARTPTS,"
            f"{_facecam_crop_expr(facecam_pos)},scale={cam_w}:{top_h}:force_original_aspect_ratio=increase,crop={cam_w}:{top_h},setsar=1[cam]"
        )
        vf = f"{aud}{bg};{gplay};{cam};[bg][gplay]overlay=0:{top_h}[withgame];[withgame][cam]overlay={cam_x}:0[merged];[merged]{ass_f}[vout]"
    _run_clip_ffmpeg(src, out, vf, duration, sfx_wav, cwd, src_aud, seek_start=start)


def _render_clip_split(
    src: Path, out: Path, start: float, duration: float,
    ass_path: Path, facecam_pos: str = "top-left", sfx_wav: Path | None = None, cwd: Path | None = None,
) -> None:
    W, H = 1080, 1920
    face_h = 480
    gplay_h = H - face_h
    ass_f = _ass_filter(ass_path, cwd)
    src_aud = has_audio(src)
    aud = _audio_trim_expr(duration, src_aud)
    cam_crop = f"{_facecam_crop_expr(facecam_pos)}," if facecam_pos != "none" else ""
    fc = (
        f"[0:v]trim=duration={duration},setpts=PTS-STARTPTS,"
        f"{cam_crop}scale={W}:{face_h}:force_original_aspect_ratio=increase,crop={W}:{face_h}[fc]"
    )
    gplay = (
        f"[0:v]trim=duration={duration},setpts=PTS-STARTPTS,"
        f"scale={W}:{gplay_h}:force_original_aspect_ratio=increase,crop={W}:{gplay_h}[gplay]"
    )
    vf = f"{aud}{fc};{gplay};[fc][gplay]vstack[merged];[merged]{ass_f}[vout]"
    _run_clip_ffmpeg(src, out, vf, duration, sfx_wav, cwd, src_aud, seek_start=start)


def _render_clip_face_or_crop(
    src: Path, out: Path, start: float, duration: float,
    ass_path: Path, use_tracking: bool = True, sfx_wav: Path | None = None, cwd: Path | None = None,
) -> list[list[float]] | None:
    """Active-speaker face tracking layout via reframe.py (falls back cleanly to center 9:16 crop)."""
    W, H = 1080, 1920
    ass_f = _ass_filter(ass_path, cwd)
    src_aud = has_audio(src)
    hook_faces = None

    seg_file = (cwd or out.parent) / f"seg_{uuid.uuid4().hex[:6]}.mp4"
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.2f}", "-t", f"{duration:.2f}", "-i", str(src),
             "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
             *(["-c:a", "aac", "-b:a", "192k"] if src_aud else ["-an"]), str(seg_file)],
            check=True, capture_output=True, timeout=180,
        )
        v_graph = None
        if use_tracking and cwd is not None:
            try:
                info = reframe.analyze(str(seg_file), 0.0, duration, layout="track")
                hook_faces = info.get("hook_faces") or None
                v_graph, _ = reframe.graph(info, cwd / "track.cmd", "track.cmd", W=W, H=H)
            except Exception:
                v_graph = None
        if not v_graph:
            v_graph = f"[0:v]fps=30,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[v]"

        aud = "[0:a]aresample=async=1:first_pts=0[a];" if src_aud else ""
        vf = f"{aud}{v_graph};[v]{ass_f}[vout]"
        _run_clip_ffmpeg(seg_file, out, vf, duration, sfx_wav, cwd, src_aud)
    finally:
        seg_file.unlink(missing_ok=True)
    return hook_faces


def _render_simple_fallback(src: Path, out: Path, start: float, duration: float) -> None:
    W, H = 1080, 1920
    vf = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black"
    cmd = [
        "ffmpeg", "-y", "-ss", str(start), "-i", str(src),
        "-t", str(duration), "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        *METADATA_SCRUB, "-movflags", "+faststart", str(out),
    ]
    r = subprocess.run(cmd, capture_output=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"Safe fallback render failed: {(r.stderr or b'').decode('utf-8', 'replace')[-200:]}")


def _empty_ass() -> str:
    return (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n"
        "[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,"
        "OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,"
        "Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
        "Style: Default,Arial,72,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,"
        "-1,0,0,0,100,100,0,0,1,4,2,5,40,40,40,1\n\n"
        "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n"
    )


def _render_one_clip(
    render_src: Path, out_path: Path, render_start: float, clip_dur: float,
    clip_words: list[dict], layout: str, facecam_pos: str,
    caption_style: str, caption_lang: str, lang_code: str,
    hook_text: str, hook_on: bool, hook_style: str, sfx_on: bool,
    highlight_words: list[str] | None, ass_path: Path, poster_path: Path, log,
) -> None:
    ass_style = CAPTION_STYLE_MAP.get(caption_style, "hormozi")
    mapped_layout = "gameplay_reference" if layout in ("timely", "gameplay") else layout

    hy = None
    if hook_on and hook_text:
        try:
            hy = hooks.choose_hook_y(
                str(render_src), render_start, H=1920,
                layout=mapped_layout, caption_y_margin=380,
                pip_bottom_px=400 if mapped_layout == "gameplay_reference" else 0,
            )
        except Exception:
            hy = None

    try:
        ass_content = build_ass(
            clip_words,
            style=ass_style,
            lang="en" if caption_lang in ("en", "hinglish") else (lang_code if lang_code != "auto" else "en"),
            hook=hook_text if (hook_on and hook_text) else None,
            hook_style=hook_style or "pill",
            hook_y=hy,
            highlight_words=highlight_words,
            W=1080,
            H=1920,
            layout=mapped_layout,
            y_margin=380,
        )
        ass_path.write_text(ass_content, encoding="utf-8")
    except Exception as e:
        log(f"⚠️ Caption build warning: {e} — using fallback captions")
        ass_path.write_text(_empty_ass(), encoding="utf-8")

    with ffmpeg_workdir(stage_fonts=True) as work_dir:
        shutil.copy2(ass_path, work_dir / ass_path.name)
        ass_work = work_dir / ass_path.name
        sfx_wav = None
        if sfx_on:
            try:
                evs = sfx_engine.hook_sfx_events(
                    has_hook=True,
                    cut_times=[round(min(clip_dur - 1.0, t), 2) for t in (8.0, 18.0, 32.0) if t < clip_dur - 1.5],
                )
                sfx_wav = sfx_engine.render_sfx_track(evs, clip_dur, work_dir / "sfx.wav", master_gain=0.42)
            except Exception:
                sfx_wav = None

        try:
            if layout in ("timely", "gameplay"):
                _render_clip_timely(render_src, out_path, render_start, clip_dur, ass_work, facecam_pos, sfx_wav=sfx_wav, cwd=work_dir)
            elif layout == "blur":
                _render_clip_blur(render_src, out_path, render_start, clip_dur, ass_work, facecam_pos, sfx_wav=sfx_wav, cwd=work_dir)
            elif layout == "split":
                _render_clip_split(render_src, out_path, render_start, clip_dur, ass_work, facecam_pos, sfx_wav=sfx_wav, cwd=work_dir)
            elif layout == "face":
                _render_clip_face_or_crop(render_src, out_path, render_start, clip_dur, ass_work, use_tracking=True, sfx_wav=sfx_wav, cwd=work_dir)
            else:
                _render_clip_face_or_crop(render_src, out_path, render_start, clip_dur, ass_work, use_tracking=False, sfx_wav=sfx_wav, cwd=work_dir)
        except Exception as render_err:
            log(f"⚠️ Render warning: {str(render_err)[:180]}. Trying safe fallback…")
            _render_simple_fallback(render_src, out_path, render_start, clip_dur)

    if out_path.exists():
        poster_ss = min(max(0.1, clip_dur * 0.25), 1.0)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", f"{poster_ss:.2f}", "-i", str(out_path), "-frames:v", "1", "-q:v", "3", str(poster_path)],
            capture_output=True, timeout=20,
        )


# ---------------------------------------------------------------------------
# Main processing pipeline
# ---------------------------------------------------------------------------

def _process_job(jid: str) -> None:
    with _sem:
        _run_pipeline(jid)


def _run_pipeline(jid: str) -> None:
    state = _load_state(jid)
    d = _jdir(jid)

    def log(msg: str) -> None:
        _append_log(jid, msg)
        state["log_tail"] = msg
        _save_state(jid, state)

    def fail(msg: str) -> None:
        state["status"] = "error"
        state["error"] = msg
        _save_state(jid, state)
        log(f"❌ FAILED: {msg}")

    try:
        state["status"] = "running"
        state["progress"] = 0
        _save_state(jid, state)

        url = state.get("url", "")
        file_path_str = state.get("file_path", "")
        mode = state.get("mode", "fast")
        layout = state.get("layout", "timely")
        facecam_pos = state.get("facecam_pos", "top-right")
        count = int(state.get("count", 5))
        min_len = float(state.get("min_len", 30))
        max_len = float(state.get("max_len", 60))
        caption_style = state.get("caption_style", "timely")
        caption_lang = state.get("caption_lang", "hinglish")
        caption_acc = state.get("caption_acc", "fast")
        hook_on = bool(state.get("hook_on", False))
        hook_style = state.get("hook_style", "pill")
        sfx_on = bool(state.get("sfx_on", True))
        whisper_model = WHISPER_MODEL_MAP.get(caption_acc, os.getenv("WHISPER_MODEL", "small"))

        log("⬇️ Preparing video source…")
        wav_path = d / "audio.wav"
        words = None
        lang_code = "auto"
        src_video = None
        heatmap = None

        if file_path_str:
            src_video = Path(file_path_str)
            if not src_video.exists():
                return fail(f"Uploaded file not found: {file_path_str}")
            log(f"📁 Using uploaded file: {src_video.name}")
            total_dur = ffprobe_duration(src_video)
            _extract_audio_wav(src_video, wav_path)
        elif url:
            log(f"⚡ Fetching metadata & audio stream: {url}")
            yt_title, heatmap = _fetch_youtube_info_and_heatmap(url, log)
            if yt_title:
                state["title"] = yt_title
                _save_state(jid, state)

            total_dur = _download_audio_fast(url, wav_path, log)
            if total_dur < 10:
                log("Audio stream fetch small; falling back to video download…")
                src_video = d / "source.mp4"
                _download_video(url, src_video, mode, log)
                total_dur = ffprobe_duration(src_video)
                _extract_audio_wav(src_video, wav_path)

            yt_caps = _try_youtube_json3_neon(url, d, log, caption_lang=caption_lang)
            if yt_caps:
                words, yt_lang = yt_caps
                lang_code = yt_lang
        else:
            return fail("No URL or file provided")

        if total_dur < 10:
            return fail(f"Video too short ({total_dur:.1f}s). Need at least 10 seconds.")

        log(f"✅ Source ready: {total_dur:.0f}s duration")
        state["progress"] = 25
        state["duration"] = round(total_dur, 1)
        _save_state(jid, state)

        # 2. Transcription (Groq Cloud 216x -> faster-whisper fallback)
        if not words:
            lang_code_map = {"auto": "auto", "english": "en", "en": "en", "hindi": "hi", "hi": "hi", "hinglish": "hi"}
            lang_code = lang_code_map.get(caption_lang, "auto")
            words = _transcribe_groq_cloud(wav_path, total_dur, lang_code, log)
            if not words:
                log(f"🗣️ Transcribing locally with faster-whisper ({whisper_model})…")
                words = _transcribe_audio(wav_path, whisper_model, lang_code)
            log(f"✅ Transcribed {len(words)} words")

        words = brain.clean_stutters(words)
        raw_words = [dict(w) for w in words]
        if caption_lang in ("hinglish", "auto") and (lang_code == "hi" or any(roman.has_devanagari(w.get("w", "")) for w in words)):
            for w in words:
                if roman.needs_roman(w["w"]) or not roman.drawable(w["w"]):
                    w["w"] = roman.to_roman(w["w"])

        # Save original + processed transcript for YouTube SEO kit & lossless clip re-renders
        (d / "transcript_raw.json").write_text(json.dumps(raw_words, ensure_ascii=False), encoding="utf-8")
        (d / "transcript.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")

        state["progress"] = 50
        _save_state(jid, state)

        # 3. Moment detection (Deep AI Viral Hooks when mode=deep & AI key set; else Heatmap + RMS + Sentences)
        log("🔍 Detecting viral moments…")
        rms = _compute_rms_energy(wav_path, window_sec=1.0)
        sents = brain.sentences(words)

        moments: list[dict] = []
        has_ai = bool(
            quota.get_provider_keys("gemini")
            or quota.get_provider_keys("groq")
            or (os.getenv("LLM_BASE_URL") or "").strip()
            or llm.omniroute_enabled()
            or any((os.getenv(k) or "").strip() for k in ("CEREBRAS_API_KEY", "MISTRAL_API_KEY", "OPENROUTER_API_KEY"))
        )
        if mode == "deep" and has_ai and sents:
            try:
                log("🧠 Deep mode: running 2-pass Gemini Viral Hook Scout…")
                energy_list = rms.tolist() if len(rms) else []
                ai_picks = brain.pick(
                    sents, energy_list, n=count, min_s=min_len, max_s=max_len,
                    note=state.get("title") or url or "video", dur_total=total_dur,
                    words=words, allow_loudness_fallback=True,
                )
                for ap in ai_picks:
                    moments.append({
                        "start": ap["start"],
                        "end": ap["end"],
                        "score": round(float(ap.get("score", 75)) / 100.0, 3),
                        "title": ap.get("title", ""),
                        "hook": ap.get("hook", ""),
                        "highlight_words": ap.get("highlight_words") or [],
                        "why": ap.get("why", ""),
                    })
                log(f"🎯 AI selected {len(moments)} viral hook moments")
            except Exception as ai_err:
                log(f"⚠️ AI hook scout skipped ({str(ai_err)[:90]}), using Heatmap + RMS peaks…")

        if not moments:
            moments = _detect_moments(rms, words, total_dur, count, min_len, max_len, heatmap=heatmap, sents=sents)
            log(f"🎯 Found {len(moments)} candidate moments")

        state["progress"] = 55
        state["moments"] = moments
        _save_state(jid, state)

        # 4. Render each clip
        clips_dir = d / "clips"
        clips_dir.mkdir(exist_ok=True)
        clips = []

        for idx, moment in enumerate(moments):
            clip_start = max(0.0, float(moment["start"]))
            clip_end = min(total_dur, float(moment["end"]))
            avail_dur = max(1.0, total_dur - clip_start)
            clip_dur = min(avail_dur, max(min_len * 0.7, min(max_len, clip_end - clip_start)))

            clip_id = f"clip_{idx + 1:02d}"
            out_path = clips_dir / f"{clip_id}.mp4"
            ass_path = clips_dir / f"{clip_id}.ass"
            poster_path = clips_dir / f"{clip_id}.jpg"

            log(f"🎬 Rendering clip {idx + 1}/{len(moments)} ({clip_start:.1f}s → {clip_start + clip_dur:.1f}s)…")

            clip_src_temp = None
            if src_video and src_video.exists():
                render_src = src_video
                render_start = clip_start
            else:
                clip_src_temp = clips_dir / f"src_{clip_id}.mp4"
                log(f"⬇️ Section fetch {clip_start:.0f}s–{clip_start + clip_dur:.0f}s…")
                ok_sec = _download_section(url, clip_src_temp, clip_start, clip_dur, log)
                if ok_sec and clip_src_temp.exists() and clip_src_temp.stat().st_size > 10000:
                    render_src = clip_src_temp
                    render_start = 0.0
                else:
                    log("⚠️ Section fetch fallback; downloading source video…")
                    src_video = d / "source.mp4"
                    _download_video(url, src_video, mode, log)
                    render_src = src_video
                    render_start = clip_start

            clip_words = [
                {"w": w["w"], "s": round(w["s"] - clip_start, 3), "e": round(w["e"] - clip_start, 3)}
                for w in words
                if w["s"] >= clip_start - 0.1 and w["e"] <= clip_start + clip_dur + 0.8
            ]
            for cw in clip_words:
                cw["s"] = max(0.0, cw["s"])
                cw["e"] = max(cw["s"] + 0.05, cw["e"])

            if caption_lang in ("hinglish", "en"):
                for cw in clip_words:
                    if roman.needs_roman(cw["w"]) or not roman.drawable(cw["w"]):
                        cw["w"] = roman.to_roman(cw["w"])

            if mode == "deep" and has_ai and 0 < len(clip_words) <= 280:
                try:
                    clip_words = brain.proofread_words(
                        clip_words,
                        title_context=state.get("title") or "",
                        script_hint="hinglish" if caption_lang == "hinglish" else "english",
                    )
                except Exception:
                    pass

            clip_title = moment.get("title") or " ".join(w["w"] for w in clip_words[:7]).strip() or f"Clip {idx + 1}"
            hook_text = moment.get("hook") or (clip_title[:42].upper() if hook_on else "")

            _render_one_clip(
                render_src=render_src,
                out_path=out_path,
                render_start=render_start,
                clip_dur=clip_dur,
                clip_words=clip_words,
                layout=layout,
                facecam_pos=facecam_pos,
                caption_style=caption_style,
                caption_lang=caption_lang,
                lang_code=lang_code,
                hook_text=hook_text,
                hook_on=hook_on,
                hook_style=hook_style,
                sfx_on=sfx_on,
                highlight_words=moment.get("highlight_words"),
                ass_path=ass_path,
                poster_path=poster_path,
                log=log,
            )

            if clip_src_temp and clip_src_temp.exists():
                clip_src_temp.unlink(missing_ok=True)

            clip_info = {
                "id": clip_id,
                "index": idx + 1,
                "title": clip_title[:65],
                "hook": hook_text[:60],
                "why": moment.get("why", ""),
                "start": clip_start,
                "end": round(clip_start + clip_dur, 2),
                "duration": round(clip_dur, 1),
                "score": moment.get("score", 0.0),
                "highlight_words": moment.get("highlight_words") or [],
                "layout": layout,
                "facecam_pos": facecam_pos,
                "caption_style": caption_style,
                "caption_lang": caption_lang,
                "hook_on": hook_on,
                "hook_style": hook_style,
                "sfx_on": sfx_on,
                "file": f"/api/neon/media/{jid}/clips/{clip_id}.mp4",
                "poster": f"/api/neon/media/{jid}/clips/{clip_id}.jpg" if poster_path.exists() else None,
                "ass": f"/api/neon/media/{jid}/clips/{clip_id}.ass",
                "status": "done" if out_path.exists() else "error",
                "approved": False,
                "words": clip_words,
            }
            clips.append(clip_info)
            state["clips"] = clips
            state["progress"] = 55 + int(40 * (idx + 1) / max(1, len(moments)))
            _save_state(jid, state)
            log(f"✅ Clip {idx + 1} done -> {out_path.name}")

        state["status"] = "done"
        state["progress"] = 100
        state["clips"] = clips
        state["done_at"] = time.time()
        _save_state(jid, state)
        log(f"🎉 All {len(clips)} clips ready!")

    except Exception as ex:
        import traceback
        tb = traceback.format_exc()
        fail(f"{ex}\n{tb[-600:]}")
    finally:
        _cleanup_job_temps(d, purge_source=bool(state.get("url") and not state.get("file_path")))


def _try_youtube_json3_neon(url: str, d: Path, log, caption_lang: str = "hinglish") -> tuple[list[dict], str] | None:
    try:
        sub_dir = d / "ytsub"
        sub_dir.mkdir(exist_ok=True)
        # If user explicitly chose Pure English, only use English YouTube captions (so Hindi audio falls back to Whisper/translate!)
        if caption_lang == "en":
            sub_langs = "en-orig,en"
        else:
            sub_langs = "hi-orig,hi,en-orig,en"
        subprocess.run(
            [
                *ytdlp_base(),
                "--skip-download", "--write-auto-subs", "--write-subs",
                "--sub-format", "json3",
                "--sub-langs", sub_langs,
                "-o", str(sub_dir / "cap.%(ext)s"),
                "--", url,
            ],
            capture_output=True, text=True, timeout=60,
        )
        files = list(sub_dir.glob("*.json3"))
        if not files:
            return None
        if caption_lang == "en":
            chosen = next((f for f in files if "en-orig" in f.name), None) or next((f for f in files if ".en" in f.name), files[0])
        else:
            chosen = (
                next((f for f in files if "hi-orig" in f.name), None)
                or next((f for f in files if ".hi." in f.name), None)
                or next((f for f in files if "en-orig" in f.name), None)
                or files[0]
            )
        data = json.loads(chosen.read_text(encoding="utf-8", errors="ignore"))
        words: list[dict] = []
        for ev in data.get("events") or []:
            t0 = (ev.get("tStartMs") or 0) / 1000.0
            ev_dur = (ev.get("dDurationMs") or 1200) / 1000.0
            raw_segs = [sg for sg in (ev.get("segs") or []) if (sg.get("utf8") or "").strip() and not (sg.get("utf8") or "").strip().startswith("[")]
            for si, sg in enumerate(raw_segs):
                toks = (sg.get("utf8") or "").split()
                if not toks:
                    continue
                ws = t0 + (sg.get("tOffsetMs") or 0) / 1000.0
                if si + 1 < len(raw_segs):
                    we_seg = t0 + (raw_segs[si + 1].get("tOffsetMs") or 0) / 1000.0
                else:
                    we_seg = t0 + ev_dur
                span = max(0.18 * len(toks), we_seg - ws)
                step = span / len(toks)
                for ti, tok in enumerate(toks):
                    words.append({"w": tok, "s": round(ws + ti * step, 2), "e": round(ws + (ti + 1) * step, 2)})
        if len(words) < 20:
            return None
        lang = "hi" if ".hi" in chosen.name else "en"
        log(f"⚡ Grabbed {len(words)} words directly from YouTube captions ({lang})")
        return words, lang
    except Exception as e:
        log(f"⚠️ YouTube auto-subs skipped: {e}")
        return None


def _download_audio_fast(url: str, out_wav: Path, log) -> float:
    d = out_wav.parent
    tpl = d / "stream_audio.%(ext)s"
    cmd = [*ytdlp_base(), "-f", "ba[abr<=64]/ba/bestaudio/best", "-o", str(tpl), "--", url]
    log("🎵 Fetching audio stream…")
    subprocess.run(cmd, capture_output=True, timeout=180)
    downloaded = next((p for p in d.glob("stream_audio.*") if p.stat().st_size > 1000), None)
    if downloaded is None:
        cmd_fb = [*ytdlp_base(), "-f", "bestaudio/best", "-o", str(tpl), "--", url]
        subprocess.run(cmd_fb, capture_output=True, timeout=300)
        downloaded = next((p for p in d.glob("stream_audio.*") if p.stat().st_size > 1000), None)

    try:
        if downloaded and downloaded.exists():
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", str(downloaded), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav)],
                capture_output=True, timeout=120,
            )
    finally:
        for p in d.glob("stream_audio.*"):
            p.unlink(missing_ok=True)
    return ffprobe_duration(out_wav)


def _download_section(url: str, out: Path, start: float, duration: float, log) -> bool:
    s = max(0.0, start)
    e = s + duration
    max_h = int(os.getenv("MAX_HEIGHT", "1080") or 1080)
    fmt = f"bv*[height<={min(1080, max_h)}][ext=mp4]+ba[ext=m4a]/b[height<={min(1080, max_h)}]/b"
    cmd = [
        *ytdlp_base(),
        "--download-sections", f"*{s:.2f}-{e:.2f}",
        "--force-keyframes-at-cuts",
        "-f", fmt,
        "--merge-output-format", "mp4",
        "-o", str(out),
        "--", url,
    ]
    r = subprocess.run(cmd, capture_output=True, timeout=180)
    return r.returncode == 0 and out.exists() and out.stat().st_size > 10000


def _download_video(url: str, out: Path, mode: str, log) -> None:
    fmt = (
        "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]/best"
        if mode == "fast"
        else "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
    )
    cmd = [*ytdlp_base(), "-f", fmt, "--merge-output-format", "mp4", "-o", str(out), "--", url]
    r = subprocess.run(cmd, capture_output=True, timeout=600)
    if r.returncode != 0 or not out.exists():
        # Check if yt-dlp wrote a container variation (e.g. source.mp4.mkv / source.mkv) and remux if present
        alt = next((p for p in out.parent.glob(f"{out.stem}*") if p != out and p.is_file() and p.stat().st_size > 10000), None)
        if alt:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(alt), "-c", "copy", str(out)], capture_output=True, timeout=120)
            alt.unlink(missing_ok=True)
        if not out.exists():
            err = (r.stderr or b"").decode("utf-8", "replace")
            raise RuntimeError(yt_hint(err))
    log(f"✅ Downloaded: {out.stat().st_size // (1024 * 1024)} MB")


# ---------------------------------------------------------------------------
# API Routes
# ---------------------------------------------------------------------------

@router.post("/jobs")
async def create_job(
    url: str = Form(default=""),
    mode: str = Form(default="fast"),
    layout: str = Form(default="timely"),
    facecam_pos: str = Form(default="top-right"),
    count: int = Form(default=3),
    min_len: int = Form(default=30),
    max_len: int = Form(default=60),
    min_s: Optional[int] = Form(default=None),
    max_s: Optional[int] = Form(default=None),
    caption_style: str = Form(default="timely"),
    caption_lang: str = Form(default="hinglish"),
    lang: Optional[str] = Form(default=None),
    caption_acc: str = Form(default="fast"),
    accuracy: Optional[str] = Form(default=None),
    hook_on: bool = Form(default=False),
    hook_style: str = Form(default="pill"),
    sfx_on: bool = Form(default=True),
    file: Optional[UploadFile] = File(default=None),
):
    if min_s is not None:
        min_len = min_s
    if max_s is not None:
        max_len = max_s
    if lang is not None:
        caption_lang = lang
    if accuracy is not None:
        caption_acc = accuracy

    if not url and (not file or not file.filename):
        raise HTTPException(400, "Provide a URL or upload a video file")

    if url:
        try:
            url = validate_url(url)
        except ValueError as e:
            raise HTTPException(400, str(e)) from e

    jid = uuid.uuid4().hex[:12]
    d = _jdir(jid)
    file_path_str = ""
    title = url or ""

    if file and file.filename:
        ext = Path(file.filename).suffix or ".mp4"
        dest = d / f"source{ext}"
        with open(dest, "wb") as out_f:
            while chunk := await file.read(1024 * 1024):
                out_f.write(chunk)
        file_path_str = str(dest)
        title = file.filename

    eff_min = max(10, min(90, min_len))
    eff_max = max(eff_min + 5, min(120, max_len))

    state = {
        "id": jid,
        "status": "queued",
        "progress": 0,
        "url": url,
        "file_path": file_path_str,
        "title": title,
        "mode": mode,
        "layout": layout,
        "facecam_pos": facecam_pos,
        "count": max(1, min(12, count)),
        "min_len": eff_min,
        "max_len": eff_max,
        "caption_style": caption_style,
        "caption_lang": caption_lang,
        "caption_acc": caption_acc,
        "hook_on": hook_on,
        "hook_style": hook_style,
        "sfx_on": sfx_on,
        "clips": [],
        "moments": [],
        "log_tail": "Queued…",
        "created_at": time.time(),
        "done_at": None,
        "error": None,
        "duration": None,
    }
    _save_state(jid, state)
    threading.Thread(target=_process_job, args=(jid,), daemon=True).start()
    return {"id": jid, "status": "queued"}


@router.get("/jobs")
def list_jobs():
    return _all_jobs()


@router.get("/jobs/{jid}")
def get_job(jid: str):
    return _load_state(jid)


@router.delete("/jobs/{jid}")
def delete_job(jid: str):
    safe_id(jid, "neon_job_id")
    d = NEON_DIR / jid
    if d.exists():
        shutil.rmtree(d, ignore_errors=True)
    return {"ok": True}


@router.post("/jobs/{jid}/retry")
def retry_job(jid: str):
    state = _load_state(jid)
    if state.get("status") in ("running", "queued"):
        raise HTTPException(409, "Job is already running")
    d = _jdir(jid)
    (d / "log.txt").unlink(missing_ok=True)
    shutil.rmtree(d / "clips", ignore_errors=True)
    _cleanup_job_temps(d, purge_source=False)
    state["status"] = "queued"
    state["progress"] = 0
    state["error"] = None
    state["clips"] = []
    state["log_tail"] = "Retrying…"
    _save_state(jid, state)
    threading.Thread(target=_process_job, args=(jid,), daemon=True).start()
    return {"id": jid, "status": "queued"}


@router.post("/jobs/{jid}/clips/{clip_id}/approve")
def approve_clip(jid: str, clip_id: str, approved: bool | None = None):
    with _state_lock:
        state = _load_state(jid)
        for c in state.get("clips", []):
            if c["id"] == clip_id:
                c["approved"] = (not bool(c.get("approved"))) if approved is None else bool(approved)
                _save_state(jid, state)
                return {"ok": True, "approved": c["approved"]}
    raise HTTPException(404, "Clip not found")


@router.post("/jobs/{jid}/clips/{clip_id}/rerender")
async def rerender_clip(
    jid: str,
    clip_id: str,
    caption_style: str = Form(default=""),
    caption_lang: str = Form(default=""),
    layout: str = Form(default=""),
    facecam_pos: str = Form(default=""),
    hook: Optional[str] = Form(default=None),
    hook_style: str = Form(default=""),
    hook_on: Optional[bool] = Form(default=None),
    sfx_on: Optional[bool] = Form(default=None),
):
    with _state_lock:
        state = _load_state(jid)
        clip = next((c for c in state.get("clips", []) if c["id"] == clip_id), None)
        if not clip:
            raise HTTPException(404, "Clip not found")

        eff_style = caption_style or clip.get("caption_style") or state.get("caption_style", "timely")
        eff_lang = caption_lang or clip.get("caption_lang") or state.get("caption_lang", "hinglish")
        eff_layout = layout or clip.get("layout") or state.get("layout", "timely")
        eff_facecam = facecam_pos or clip.get("facecam_pos") or state.get("facecam_pos", "top-right")
        eff_hstyle = hook_style or clip.get("hook_style") or state.get("hook_style", "pill")
        eff_hon = bool(clip.get("hook_on", state.get("hook_on", False))) if hook_on is None else bool(hook_on)
        eff_sfx = bool(clip.get("sfx_on", state.get("sfx_on", True))) if sfx_on is None else bool(sfx_on)
        if hook is not None:
            clip["hook"] = hook.strip()[:60]
            if not clip["hook"] and hook_on is None:
                eff_hon = False

        clip.update({
            "caption_style": eff_style,
            "caption_lang": eff_lang,
            "layout": eff_layout,
            "facecam_pos": eff_facecam,
            "hook_style": eff_hstyle,
            "hook_on": eff_hon,
            "sfx_on": eff_sfx,
            "status": "running",
        })
        _save_state(jid, state)

    def do_rerender():
        d = _jdir(jid)
        st = _load_state(jid)
        clip_obj = next((c for c in st.get("clips", []) if c["id"] == clip_id), None)
        if not clip_obj:
            return

        src_video = None
        for ext in (".mp4", ".webm", ".mkv", ".mov"):
            cand = d / f"source{ext}"
            if cand.exists():
                src_video = cand
                break
        fp = st.get("file_path", "")
        if fp and Path(fp).exists():
            src_video = Path(fp)

        c_start = float(clip_obj["start"])
        c_dur = float(clip_obj["duration"])
        clips_dir = d / "clips"
        out_path = clips_dir / f"{clip_id}.mp4"
        ass_path = clips_dir / f"{clip_id}.ass"
        poster_path = clips_dir / f"{clip_id}.jpg"
        temp_sec = None

        try:
            if src_video and src_video.exists():
                render_src, render_start = src_video, c_start
            elif st.get("url"):
                temp_sec = clips_dir / f"re_{clip_id}_{uuid.uuid4().hex[:6]}.mp4"
                ok = _download_section(st["url"], temp_sec, c_start, c_dur, lambda m: _append_log(jid, m))
                if not ok:
                    raise RuntimeError("Could not re-fetch video slice from source URL")
                render_src, render_start = temp_sec, 0.0
            else:
                raise RuntimeError("Source video no longer available")

            # Use lossless transcript_raw.json if present so toggling hi <-> hinglish works cleanly
            raw_path = d / "transcript_raw.json"
            tr_path = d / "transcript.json"
            c_words = None
            if raw_path.exists():
                all_w = json.loads(raw_path.read_text(encoding="utf-8"))
                c_words = [
                    {"w": w["w"], "s": max(0.0, round(w["s"] - c_start, 3)), "e": max(0.05, round(w["e"] - c_start, 3))}
                    for w in all_w if w["s"] >= c_start - 0.1 and w["e"] <= c_start + c_dur + 0.8
                ]
            if not c_words:
                c_words = [dict(w) for w in (clip_obj.get("words") or [])]
            if not c_words and tr_path.exists():
                all_w = json.loads(tr_path.read_text(encoding="utf-8"))
                c_words = [
                    {"w": w["w"], "s": max(0.0, round(w["s"] - c_start, 3)), "e": max(0.05, round(w["e"] - c_start, 3))}
                    for w in all_w if w["s"] >= c_start - 0.1 and w["e"] <= c_start + c_dur + 0.8
                ]

            c_lang = clip_obj.get("caption_lang") or st.get("caption_lang", "hinglish")
            if c_lang in ("hinglish", "en"):
                for cw in c_words:
                    if roman.needs_roman(cw["w"]) or not roman.drawable(cw["w"]):
                        cw["w"] = roman.to_roman(cw["w"])

            _render_one_clip(
                render_src=render_src,
                out_path=out_path,
                render_start=render_start,
                clip_dur=c_dur,
                clip_words=c_words,
                layout=clip_obj.get("layout") or st.get("layout", "timely"),
                facecam_pos=clip_obj.get("facecam_pos") or st.get("facecam_pos", "top-right"),
                caption_style=clip_obj.get("caption_style") or st.get("caption_style", "timely"),
                caption_lang=c_lang,
                lang_code="hi" if c_lang in ("hi", "hinglish") else "en",
                hook_text=clip_obj.get("hook") or "",
                hook_on=bool(clip_obj.get("hook_on", st.get("hook_on", False))),
                hook_style=clip_obj.get("hook_style") or st.get("hook_style", "pill"),
                sfx_on=bool(clip_obj.get("sfx_on", st.get("sfx_on", True))),
                highlight_words=clip_obj.get("highlight_words"),
                ass_path=ass_path,
                poster_path=poster_path,
                log=lambda m: _append_log(jid, m),
            )
            stamp = int(time.time())
            clip_obj["status"] = "done" if out_path.exists() else "error"
            clip_obj["file"] = f"/api/neon/media/{jid}/clips/{clip_id}.mp4?t={stamp}"
            if poster_path.exists():
                clip_obj["poster"] = f"/api/neon/media/{jid}/clips/{clip_id}.jpg?t={stamp}"
            clip_obj["words"] = c_words
        except Exception as ex:
            clip_obj["status"] = "error"
            _append_log(jid, f"Re-render error: {ex}")
        finally:
            if temp_sec and temp_sec.exists():
                temp_sec.unlink(missing_ok=True)

        # Atomic merge under lock so concurrent approve / rerender updates are never clobbered!
        with _state_lock:
            fresh = _load_state(jid)
            fresh["clips"] = [
                {**clip_obj, "approved": c.get("approved", False)} if c["id"] == clip_id else c
                for c in fresh.get("clips", [])
            ]
            _save_state(jid, fresh)

    threading.Thread(target=do_rerender, daemon=True).start()
    return {"ok": True, "status": "running"}


@router.post("/jobs/{jid}/studio")
def neon_studio_kit(jid: str):
    """Generate viral YouTube titles, thumbnail hooks, description, chapters & hashtags for a Neon job."""
    d = _jdir(jid)
    st = _load_state(jid)
    tr_path = d / "transcript.json"
    if tr_path.exists():
        words = json.loads(tr_path.read_text(encoding="utf-8"))
        # Include periodic [mm:ss] markers so chapters aren't hallucinated
        parts, buf, next_mark = [], [], 0.0
        for w in words:
            ws = float(w.get("s", 0.0))
            if ws >= next_mark and buf:
                parts.append(f"[{int(next_mark // 60):02d}:{int(next_mark % 60):02d}] " + " ".join(buf))
                buf = []
                next_mark = ws + 15.0
            elif not parts and not buf:
                next_mark = ws + 15.0
            buf.append(w.get("w", ""))
        if buf:
            parts.append(" ".join(buf))
        text = "\n".join(parts)
    else:
        text = " ".join(c.get("title", "") for c in st.get("clips", []))
    if not text.strip():
        raise HTTPException(400, "No transcript available for this job")
    try:
        return llm.studio_text(f"Video Title: {st.get('title', '')}\n\n{text}")
    except Exception as e:
        raise HTTPException(502, str(e)[:280]) from e


class NeonThumbReq(BaseModel):
    clip: str
    t: float = 2.0
    text: str = ""


@router.post("/jobs/{jid}/thumbnail")
def neon_thumbnail(jid: str, b: NeonThumbReq):
    """Render a 1280x720 high-contrast thumbnail JPG from a rendered Neon clip + bold overlay text."""
    from PIL import Image, ImageDraw, ImageFont

    safe_id(b.clip, "clip_id")
    d = _jdir(jid)
    clip_mp4 = d / "clips" / f"{b.clip}.mp4"
    if not clip_mp4.exists():
        raise HTTPException(404, "Clip video not found")

    dur = ffprobe_duration(clip_mp4)
    seek_t = max(0.0, min(max(0.0, dur - 0.15), float(b.t))) if dur > 0 else 0.0

    raw_jpg = d / "clips" / f"{b.clip}_thumb_raw.jpg"
    out_jpg = d / "clips" / f"{b.clip}_thumb.jpg"
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", f"{seek_t:.2f}", "-i", str(clip_mp4),
             "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720",
             "-frames:v", "1", "-q:v", "2", str(raw_jpg)],
            check=True, capture_output=True, timeout=25,
        )
        if not raw_jpg.exists():
            raise RuntimeError("Could not extract thumbnail frame from clip")
        im = Image.open(raw_jpg).convert("RGB")
        txt = (b.text or "").strip()
        if txt:
            has_deva = roman.has_devanagari(txt)
            if not has_deva:
                txt = txt.upper()
            draw = ImageDraw.Draw(im)
            font_p = FONTS_DIR / ("NotoSansDevanagari-Bold.ttf" if has_deva else "Poppins-ExtraBold.ttf")
            if not font_p.exists():
                font_p = FONTS_DIR / "Poppins-ExtraBold.ttf"
            size = 96
            font = ImageFont.load_default()
            while size >= 44:
                try:
                    font = ImageFont.truetype(str(font_p), size) if font_p.exists() else ImageFont.load_default()
                except Exception:
                    font = ImageFont.load_default()
                    break
                bbox = draw.textbbox((0, 0), txt, font=font)
                if (bbox[2] - bbox[0]) <= 1160 or size <= 44:
                    break
                size -= 6
            bbox = draw.textbbox((0, 0), txt, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            x, y = max(40, (1280 - tw) // 2), max(40, 720 - th - 64)
            draw.text((x, y), txt, font=font, fill=(255, 230, 0), stroke_width=8, stroke_fill=(0, 0, 0))
        im.save(out_jpg, quality=92)
    finally:
        raw_jpg.unlink(missing_ok=True)
    return {"url": f"/api/neon/media/{jid}/clips/{out_jpg.name}?t={int(time.time())}"}


@router.get("/jobs/{jid}/download")
def download_neon_clips(jid: str, background_tasks: BackgroundTasks):
    """Download all clips for a neon job as a ZIP archive (cleans temp ZIP afterwards)."""
    d = _jdir(jid)
    state = _load_state(jid)
    clips = state.get("clips", [])
    clips_dir = d / "clips"
    existing = [(i, c, clips_dir / f"{c['id']}.mp4") for i, c in enumerate(clips, 1) if (clips_dir / f"{c['id']}.mp4").exists()]
    if not existing:
        raise HTTPException(404, "No rendered clips available yet for ZIP download")
    fd, tmp = tempfile.mkstemp(suffix=".zip", prefix=f"neon_{jid}_")
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_STORED) as z:
            for i, c, fp in existing:
                safe = "".join(ch if ch.isalnum() or ch in " -_" else "_" for ch in c.get("title", "clip")[:40]).strip() or c["id"]
                z.write(fp, f"{i:02d}_{safe}.mp4")
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    background_tasks.add_task(lambda p=tmp: os.path.exists(p) and os.unlink(p))
    return FileResponse(tmp, filename=f"neon_clips_{jid}.zip", media_type="application/zip")


@router.get("/jobs/{jid}/events")
def sse_events(jid: str):
    try:
        safe_id(jid, "neon_job_id")
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    log_path = NEON_DIR / jid / "log.txt"

    def _emit_new_logs(byte_pos: int) -> tuple[int, list[str]]:
        if not log_path.exists():
            return byte_pos, []
        with open(log_path, "rb") as f:
            f.seek(byte_pos)
            raw = f.read()
            new_pos = f.tell()
        if not raw:
            return new_pos, []
        txt = raw.decode("utf-8", errors="replace")
        events = []
        for line in txt.splitlines():
            if line.strip():
                events.append(f"data: {json.dumps({'type': 'log', 'msg': line}, ensure_ascii=False)}\n\n")
        return new_pos, events

    def gen():
        pos = 0
        last_state_check = 0.0
        while True:
            try:
                now = time.time()
                pos, log_evs = _emit_new_logs(pos)
                for ev in log_evs:
                    yield ev

                if now - last_state_check > 1.0:
                    if not _state_path(jid).exists():
                        yield f"data: {json.dumps({'type': 'done', 'status': 'error'})}\n\n"
                        return
                    st = _load_state(jid)
                    status = st.get("status", "running")
                    progress = st.get("progress", 0)
                    yield f"data: {json.dumps({'type': 'progress', 'value': progress, 'status': status})}\n\n"
                    last_state_check = now
                    if status in ("done", "error"):
                        pos, tail_evs = _emit_new_logs(pos)
                        for ev in tail_evs:
                            yield ev
                        yield f"data: {json.dumps({'type': 'done', 'status': status})}\n\n"
                        return
            except GeneratorExit:
                return
            except Exception:
                pass
            time.sleep(0.5)

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/media/{jid}/{rest:path}")
def serve_media(jid: str, rest: str):
    safe_id(jid, "neon_job_id")
    clean = rest.replace("..", "").lstrip("/")
    p = (NEON_DIR / jid / clean).resolve()
    try:
        p.relative_to((NEON_DIR / jid).resolve())
    except ValueError as e:
        raise HTTPException(403, "Access denied") from e
    if not p.exists() or not p.is_file():
        raise HTTPException(404, "File not found")
    suffix = p.suffix.lower()
    mt = {
        ".mp4": "video/mp4",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".ass": "text/plain; charset=utf-8",
        ".wav": "audio/wav",
        ".json": "application/json",
    }.get(suffix, "application/octet-stream")
    return FileResponse(str(p), media_type=mt)
