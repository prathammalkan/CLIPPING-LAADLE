"""Thread-safe procedural 48kHz foley & SFX generator powered by extracted/lemo-core/audio/sfx.py (MIT)."""
from __future__ import annotations
import sys
import threading
from pathlib import Path
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
LEMO_AUDIO_DIR = ROOT_DIR / "extracted" / "lemo-core" / "audio"
SR = 48000
_SFX_LOCK = threading.Lock()


def _load_sfx():
    if str(LEMO_AUDIO_DIR) not in sys.path:
        sys.path.insert(0, str(LEMO_AUDIO_DIR))
    import sfx  # type: ignore
    return sfx


def render_sfx_track(events: list[dict], duration: float, out_wav: Path, master_gain: float = 0.42) -> Path | None:
    """Synthesize a stereo 48kHz WAV track of procedural foley events: [{t, kind, gain?, pan?, dur?}]."""
    if not events or duration <= 0.1:
        return None
    try:
        import soundfile as sf
        sfx = _load_sfx()
    except Exception:
        return None

    n = int(round((duration + 0.5) * SR))
    buf = np.zeros((n, 2), dtype=np.float32)

    # Guard sfx module's shared _rng across CLIP_WORKERS threads!
    with _SFX_LOCK:
        for ev in events:
            t = float(ev.get("t", 0.0))
            if t < 0 or t > duration:
                continue
            kind = str(ev.get("kind", "whoosh")).lower()
            gain = float(ev.get("gain", 0.5)) * master_gain
            pan = float(ev.get("pan", 0.0))
            try:
                if kind == "whoosh":
                    snd = sfx.whoosh(d=float(ev.get("dur", 0.32)), v=1.0)
                elif kind == "pop":
                    snd = sfx.pop(v=1.0)
                elif kind == "thump":
                    snd = sfx.thump(v=1.0, f=float(ev.get("freq", 72)))
                elif kind == "ding":
                    snd = sfx.ding(v=1.0)
                elif kind == "click":
                    snd = sfx.click(pitch=float(ev.get("pitch", 1.0)), v=1.0)
                elif kind == "clack":
                    snd = sfx.clack(pitch=float(ev.get("pitch", 1.0)), v=1.0)
                elif kind == "rumble":
                    snd = sfx.rumble(d=float(ev.get("dur", 0.6)), v=1.0)
                else:
                    snd = sfx.whoosh(d=0.28, v=1.0)
                sfx.add(buf, snd, at=t, gain=gain, pan=pan)
            except Exception:
                continue

    peak = float(np.max(np.abs(buf)))
    if peak < 1e-5:
        return None
    if peak > 0.88:
        buf *= 0.88 / peak
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), buf[: int(round(duration * SR))], SR, subtype="PCM_16")
    return out_wav


def hook_sfx_events(has_hook: bool = True, cut_times: list[float] | None = None) -> list[dict]:
    """Generate tasteful viral reel SFX cues (subtle hook whoosh + cut pops)."""
    evs: list[dict] = []
    if has_hook:
        evs.append({"t": 0.03, "kind": "whoosh", "gain": 0.45, "dur": 0.28})
        evs.append({"t": 0.14, "kind": "pop", "gain": 0.35})
    for ct in (cut_times or [])[:16]:
        if ct > 0.6:
            evs.append({"t": ct, "kind": "click", "gain": 0.22})
    return evs


def motion_sfx_events(scenes: list[dict]) -> list[dict]:
    """Generate beat-aligned SFX events honoring Chief Showrunner per-scene SFX choreography."""
    evs: list[dict] = []
    t = 0.0
    valid_kinds = {"whoosh", "pop", "thump", "ding", "click", "clack", "rumble"}
    for i, s in enumerate(scenes):
        dur = max(1.5, float(s.get("dur") or 4.0))
        cue = str(s.get("sfx") or "").strip().lower()
        if cue not in valid_kinds:
            cue = "thump" if i == 0 else ("ding" if s.get("stat") else "pop")
        if i == 0:
            evs.append({"t": 0.04, "kind": cue if cue in ("thump", "rumble", "whoosh") else "thump", "gain": 0.48})
        else:
            evs.append({"t": max(0.0, t - 0.08), "kind": "whoosh", "gain": 0.30, "dur": 0.36})
            evs.append({"t": t + 0.16, "kind": cue, "gain": 0.32 if cue in ("ding", "thump") else 0.24})
        t += dur
    return evs
