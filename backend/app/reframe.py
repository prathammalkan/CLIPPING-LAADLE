"""Multi-layout 9:16 reframing: Gemini Vision layout_picker + cropdetect pillarbox stripper + 30fps SmoothedCameraman (crop@c)
+ Active Speaker + Split + 2x2 Panel + Screencast + Gaming PiP + Vision Hook Grounding + Manual Overrides."""
from __future__ import annotations
import logging
import re
import subprocess
import threading
from pathlib import Path
import numpy as np
from . import llm
from .ffutils import ffprobe_dims, ffprobe_duration

log = logging.getLogger(__name__)

even = lambda v: max(2, int(v) // 2 * 2)
clamp = lambda v, a, b: max(a, min(b, v))

_DET_LOCK = threading.Lock()
_MP_DETECTOR = None
_CV_CASCADE = None


def _detect_faces_bgr(fr: np.ndarray) -> list[tuple[float, float, float, float]]:
    """Thread-safe singleton face detector (MediaPipe primary, OpenCV Haar fallback) — zero native RAM leak."""
    global _MP_DETECTOR, _CV_CASCADE
    with _DET_LOCK:
        try:
            import cv2
            import mediapipe as mp
            if _MP_DETECTOR is None:
                _MP_DETECTOR = mp.solutions.face_detection.FaceDetection(
                    model_selection=1, min_detection_confidence=0.48
                )
            r = _MP_DETECTOR.process(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
            return [
                (b.xmin + b.width / 2, b.ymin + b.height / 2, b.width, b.height)
                for b in (x.location_data.relative_bounding_box for x in (r.detections or []))
            ]
        except Exception:
            pass
        try:
            import cv2
            if _CV_CASCADE is None:
                hc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
                if not hc.empty():
                    _CV_CASCADE = hc
            if _CV_CASCADE is not None:
                h, w = fr.shape[:2]
                return [
                    ((x + a / 2) / w, (y + b / 2) / h, a / w, b / h)
                    for x, y, a, b in _CV_CASCADE.detectMultiScale(
                        cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), 1.2, 5, minSize=(24, 24)
                    )
                ]
        except Exception:
            pass
    return []


def _close_proc(p: subprocess.Popen) -> None:
    """Safely close stdout and terminate FFmpeg pipe subprocess so it NEVER deadlocks on p.wait()."""
    try:
        if p.stdout:
            p.stdout.close()
    except Exception:
        pass
    try:
        if p.poll() is None:
            p.terminate()
            p.wait(timeout=3)
    except Exception:
        try:
            p.kill()
            p.wait(timeout=2)
        except Exception:
            pass


def detect_scene_cuts(src: str, start: float, end: float, threshold: float = 28.0) -> list[float]:
    """Detect scene cuts (in clip-relative seconds) using PySceneDetect with proper resource cleanup."""
    video = None
    try:
        from scenedetect import open_video, SceneManager
        from scenedetect.detectors import ContentDetector
        video = open_video(str(src))
        video.seek(max(0.0, start))
        sm = SceneManager()
        sm.add_detector(ContentDetector(threshold=threshold, min_scene_len=12))
        sm.detect_scenes(video=video, end_time=max(start + 0.5, end))
        cuts = [round(s[0].get_seconds() - start, 2) for s in sm.get_scene_list() if s[0].get_seconds() > start + 0.35]
        return cuts
    except Exception:
        return []
    finally:
        try:
            if video is not None and hasattr(video, "release"):
                video.release()
        except Exception:
            pass


def sample_jpeg_frames(src: str, start: float, end: float, count: int = 8, width: int = 768) -> list[bytes]:
    """Sample evenly-spaced JPEG frames via system FFmpeg (handles AV1/VP9/H264 cleanly)."""
    dur = max(0.5, end - start)
    frames: list[bytes] = []
    for i in range(count):
        t = start + dur * (i + 0.5) / count
        try:
            r = subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.2f}", "-i", str(src),
                    "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "4",
                    "-f", "image2pipe", "-vcodec", "mjpeg", "-",
                ],
                capture_output=True, timeout=25,
            )
            if r.returncode == 0 and r.stdout:
                frames.append(r.stdout)
        except Exception:
            continue
    return frames


def pick_video_layout(src: str, duration: float | None = None) -> dict:
    """OpenShorts-inspired 1-call Gemini Vision classifier (10 keyframes @ 768px = ~3k tokens, ~2s).
    Returns {"category": "talking_head"|"split"|"screencast"|"gameplay"|"vertical_in_16x9"|"general", "has_corner_webcam": bool}.
    """
    dur = duration or ffprobe_duration(src)
    if dur <= 1.0:
        return {"category": "talking_head", "has_corner_webcam": False}
    frames = sample_jpeg_frames(src, 0.0, dur, count=10, width=768)
    if not frames:
        return {"category": "talking_head", "has_corner_webcam": False}
    prompt = (
        "Inspect these evenly-spaced frames from a landscape video and classify its PRIMARY visual format for 9:16 vertical Shorts reframing.\n"
        "Choose EXACTLY ONE category:\n"
        '- "talking_head": 1 real live human speaker on camera (vlog, solo commentary, interview close-up).\n'
        '- "split": 2 live speakers side-by-side in a podcast / interview.\n'
        '- "screencast": Computer screen recording, browser tutorial, app demo, slides, coding, or YouTube dashboard (ignore small faces inside thumbnails or web pages!).\n'
        '- "gameplay": Video game footage (with or without a corner facecam).\n'
        '- "vertical_in_16x9": Vertical 9:16 phone screen or portrait video centered inside 16:9 black/blurred sidebars.\n'
        '- "general": Cinematic B-roll, text/graphics, or wide scenes without a single live speaker.\n'
        'Also set "has_corner_webcam": true ONLY if a real persistent presenter webcam box sits in a corner across most frames.\n'
        'Return ONLY JSON: {"category":"...","has_corner_webcam":bool}'
    )
    try:
        res = llm.see_json(prompt, frames)
        if isinstance(res, dict):
            cat = str(res.get("category") or "talking_head").strip().lower()
            valid = {"talking_head", "split", "screencast", "gameplay", "vertical_in_16x9", "general"}
            return {
                "category": cat if cat in valid else "talking_head",
                "has_corner_webcam": bool(res.get("has_corner_webcam", False)),
            }
    except Exception as e:
        log.warning("Vision layout_picker skipped (%s)", str(e)[:120])
    return {"category": "talking_head", "has_corner_webcam": False}


def ground_hook_with_vision(
    src: str,
    start: float,
    end: float,
    transcript: str,
    cur_hook: str,
    cur_title: str,
    lang_note: str = "",
) -> tuple[str, str] | None:
    """OpenShorts hook_grounding: rewrite screencast/tutorial hook & title from 3 actual frames on screen."""
    frames = sample_jpeg_frames(src, start, end, count=3, width=768)
    if not frames:
        return None
    prompt = (
        "Look at these 3 frames from a short vertical tutorial/screencast clip and what the speaker says.\n"
        "Write a punchy hook_text (max 6 words) and title (<=60 chars) that names what is ACTUALLY happening on screen "
        "(e.g. the exact website, tool, setting, trick, or chart shown — NOT a generic summary).\n"
        f"{lang_note}\n"
        f"Current hook: {cur_hook}\nCurrent title: {cur_title}\n"
        f"Clip transcript: {transcript[:600]}\n"
        'Return ONLY JSON: {"hook_text":"...","title":"..."}'
    )
    try:
        r = llm.see_json(prompt, frames)
        if isinstance(r, dict) and r.get("hook_text"):
            return str(r["hook_text"]).strip()[:60], str(r.get("title") or cur_title).strip()[:70]
    except Exception:
        pass
    return None


def detect_pillarbox_crop(src: str, start: float, end: float, vw: int, vh: int) -> tuple[int, int, int, int] | None:
    """Detect black pillarboxes (e.g. vertical phone video centered inside 16:9) via FFmpeg cropdetect."""
    try:
        dur = min(6.0, max(1.0, end - start))
        r = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-ss", f"{max(0.0, start):.2f}", "-t", f"{dur:.2f}",
                "-i", str(src), "-vf", "fps=2,cropdetect=24:16:0", "-an", "-f", "null", "-",
            ],
            capture_output=True, text=True, timeout=20,
        )
        matches = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", r.stderr or "")
        if not matches:
            return None
        ws = [int(m[0]) for m in matches]
        hs = [int(m[1]) for m in matches]
        xs = [int(m[2]) for m in matches]
        ys = [int(m[3]) for m in matches]
        cw = even(int(np.median(ws)))
        ch = even(int(np.median(hs)))
        cx = even(int(np.median(xs)))
        cy = even(int(np.median(ys)))
        # Trigger pillarbox strip ONLY when significant side black bars exist (>= 22% width removed) and content is tall/narrow
        if cw < vw * 0.78 and ch >= vh * 0.75 and cw >= 240:
            return cw, ch, clamp(cx, 0, vw - cw), clamp(cy, 0, vh - ch)
    except Exception:
        pass
    return None


def detect_gaming_facecam(src: str, start: float, end: float) -> list[int] | None:
    """Pure-NumPy temporal-median border + pixel-stillness gaming webcam detector (PeakCut MIT facecam.py)."""
    vw, vh = ffprobe_dims(src)
    sw, sh = 320, 180
    dur = max(1.0, end - start)
    n_samples = min(20, max(8, int(dur)))
    fps = n_samples / dur
    p = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, start):.2f}", "-t", f"{dur:.2f}",
         "-i", str(src), "-an", "-sn", "-vf", f"fps={fps:.3f},scale={sw}:{sh},format=gray",
         "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    frames = []
    fb = sw * sh
    try:
        for _ in range(n_samples):
            buf = p.stdout.read(fb)
            if len(buf) < fb:
                break
            frames.append(np.frombuffer(buf, np.uint8).reshape(sh, sw).astype(np.float32))
    finally:
        _close_proc(p)
    if len(frames) < 5:
        return None

    arr = np.stack(frames, axis=0)
    gx = np.median(np.abs(np.diff(arr, axis=2)), axis=0).mean(axis=0)
    gy = np.median(np.abs(np.diff(arr, axis=1)), axis=0).mean(axis=1)
    vx = [0] + [i + 1 for i in range(1, len(gx) - 1) if gx[i] > 2.3 * np.median(gx) and gx[i] >= gx[i - 1] and gx[i] >= gx[i + 1]] + [sw]
    vy = [0] + [i + 1 for i in range(1, len(gy) - 1) if gy[i] > 2.3 * np.median(gy) and gy[i] >= gy[i - 1] and gy[i] >= gy[i + 1]] + [sh]

    std_map = arr.std(axis=0)
    game_std = float(np.median(std_map)) + 1e-4
    frame_mean = float(arr.mean()) + 1e-4

    best = None
    best_score = 0.0
    for x0 in vx:
        for x1 in vx:
            w = x1 - x0
            if not (0.12 * sw <= w <= 0.45 * sw):
                continue
            for y0 in vy:
                for y1 in vy:
                    h = y1 - y0
                    if not (0.12 * sh <= h <= 0.50 * sh):
                        continue
                    aspect = w / max(1, h)
                    if not (0.65 <= aspect <= 2.4):
                        continue
                    if min(x0, sw - x1) > 0.14 * sw or min(y0, sh - y1) > 0.18 * sh:
                        continue
                    patch_std = std_map[y0:y1, x0:x1]
                    patch_mean = float(arr[:, y0:y1, x0:x1].mean())
                    if patch_mean < 0.28 * frame_mean:
                        continue
                    med_s = float(np.median(patch_std))
                    if med_s <= max(6.5, 0.45 * game_std) and med_s >= 0.4:
                        sc = (w * h) / (1.0 + med_s)
                        if sc > best_score:
                            best_score = sc
                            best = [
                                even(x0 * vw / sw),
                                even(y0 * vh / sh),
                                even(w * vw / sw),
                                even(h * vh / sh),
                            ]
    return best


def _mouth_energy(prev_gray: np.ndarray | None, cur_gray: np.ndarray, face: tuple[float, float, float, float]) -> float:
    """Measure mouth-ROI frame diff normalized by local brightness."""
    if prev_gray is None:
        return 0.0
    h, w = cur_gray.shape
    cx, cy, fw, fh = face
    mx0 = int(clamp((cx - fw * 0.35) * w, 0, w - 2))
    mx1 = int(clamp((cx + fw * 0.35) * w, mx0 + 2, w))
    my0 = int(clamp((cy + fh * 0.12) * h, 0, h - 2))
    my1 = int(clamp((cy + fh * 0.50) * h, my0 + 2, h))
    roi_cur = cur_gray[my0:my1, mx0:mx1]
    roi_prev = prev_gray[my0:my1, mx0:mx1]
    denom = float(roi_cur.mean()) + 15.0
    return float(np.abs(roi_cur - roi_prev).mean()) / denom * 100.0


def _interpolate_track_30fps(pts: list[list[float]], dur: float) -> list[list[float]]:
    """Interpolate 4fps SmoothedCameraman samples up to crisp 30fps so sendcmd panning never steps/teleports at 4Hz!"""
    if len(pts) < 2:
        return pts
    out: list[list[float]] = []
    step = 1.0 / 30.0
    j = 0
    t = 0.0
    while t <= dur + 0.05:
        while j + 1 < len(pts) - 1 and pts[j + 1][0] <= t:
            j += 1
        t0, x0 = pts[j]
        t1, x1 = pts[j + 1]
        if t1 > t0 + 1e-4:
            # Instant cut snap if jump > 220px between consecutive 0.25s samples
            if abs(x1 - x0) > 220.0:
                x = x1 if t >= (t0 + t1) * 0.5 else x0
            else:
                alpha = clamp((t - t0) / (t1 - t0), 0.0, 1.0)
                x = x0 + (x1 - x0) * alpha
        else:
            x = x0
        out.append([round(t, 3), round(x, 1)])
        t += step
    return out


def analyze(
    src: str,
    start: float,
    end: float,
    layout: str,
    crop_overrides: list[dict] | None = None,
    video_hint: dict | None = None,
) -> dict:
    """Analyze clip frames for pillarboxes, faces, scene cuts, active speaker, multi-speaker split/panel, screencast, or gaming facecam."""
    vw, vh = ffprobe_dims(src)
    dur = max(0.5, end - start)
    info: dict = {"layout": layout, "vw": vw, "vh": vh, "cuts": [], "hook_faces": []}

    # Already portrait (9:16-ish, NOT 1:1 square!): pass through with crisp fill
    if (vw / max(1, vh)) <= (9.0 / 16.0) * 1.06 and layout in ("auto", "track", "split", "panel", "gameplay", "gameplay_reference", "gameplay_pip"):
        info["layout"] = "vertical"
        return info

    # Manual per-scene overrides bypass ML tracking (always sorted by timestamp!)
    if crop_overrides:
        sorted_ov = sorted(
            [o for o in crop_overrides if "x" in o],
            key=lambda o: float(o.get("t", 0.0)),
        )
        if sorted_ov:
            info["layout"] = "override"
            info["overrides"] = sorted_ov
            return info

    # Check for vertical-phone-inside-16:9 black pillarboxes!
    hint_cat = (video_hint or {}).get("category") if layout == "auto" else None
    if layout in ("auto", "general", "screencast"):
        pb = detect_pillarbox_crop(src, start, end, vw, vh)
        if pb:
            cw, ch, cx, cy = pb
            # If stripped active box is already portrait-ish, fill 9:16 cleanly with ZERO black bars!
            if (cw / max(1, ch)) <= 0.78:
                info["layout"] = "pillarbox"
                info["pillarbox"] = [cw, ch, cx, cy]
                return info

    if layout == "general" or hint_cat == "general":
        info["layout"] = "general"
        return info

    if layout in ("gameplay", "gameplay_reference", "gameplay_pip") or hint_cat == "gameplay":
        fc = None
        # A calibrated source webcam box can be supplied by the calling workflow.
        box = (video_hint or {}).get("facecam")
        if isinstance(box, (list, tuple)) and len(box) == 4:
            try:
                x, y, w, h = (int(v) for v in box)
                if x >= 0 and y >= 0 and w >= 2 and h >= 2 and x + w <= vw and y + h <= vh:
                    fc = [x, y, w, h]
            except (ValueError, TypeError, OverflowError):
                pass
        if fc is None:
            fc = detect_gaming_facecam(src, start, end)
        if not fc and end - start > 8:
            # Short windows retain webcam borders that disappear in long motion averages.
            for fraction in (0.0, 0.5, 0.85):
                window_start = start + max(0.0, end - start - 8) * fraction
                fc = detect_gaming_facecam(src, window_start, min(end, window_start + 8))
                if fc:
                    break
        if not fc and layout in ("gameplay", "gameplay_reference", "gameplay_pip"):
            fpos = (video_hint or {}).get("facecam_pos", "top-left")
            if fpos and fpos != "none":
                fw = even(int(vw * 0.28))
                fh = even(int(vh * 0.35))
                if fpos == "top-left":
                    fc = [0, 0, fw, fh]
                elif fpos == "top-right":
                    fc = [even(vw - fw), 0, fw, fh]
                elif fpos == "bottom-left":
                    fc = [0, even(vh - fh), fw, fh]
                elif fpos == "bottom-right":
                    fc = [even(vw - fw), even(vh - fh), fw, fh]
                elif fpos == "bottom-centre":
                    fc = [even((vw - fw) // 2), even(vh - fh), fw, fh]
                else:
                    fc = [0, 0, fw, fh]
        if fc:
            info["layout"] = layout if layout in ("gameplay_reference", "gameplay_pip") else "gameplay"
            info["facecam"] = fc
            return info
        if layout in ("gameplay", "gameplay_reference", "gameplay_pip"):
            info["warning"] = "Facecam not detected; using blurred fallback. Review framing before export."
            info["layout"] = "general"
            return info

    # Vision classified source as a faceless screencast/tutorial -> DO NOT track thumbnail faces!
    if hint_cat == "screencast":
        if (video_hint or {}).get("has_corner_webcam"):
            fc = detect_gaming_facecam(src, start, end)
            if fc:
                info["layout"] = "screencast"
                info["webcam"] = fc
                return info
        info["layout"] = "general"
        return info

    cuts = detect_scene_cuts(src, start, end)
    info["cuts"] = cuts

    FPS, sw = 4, 480
    sh = even(sw * vh / vw)
    fb = sw * sh * 3
    samples: list[tuple[float, list[tuple[float, float, float, float, float]]]] = []

    p = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, start):.2f}", "-t", f"{dur:.2f}",
         "-i", str(src), "-an", "-sn", "-vf", f"fps={FPS},scale={sw}:{sh}",
         "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    prev_gray = None
    cut_ptr = 0
    k = 0
    try:
        while True:
            buf = p.stdout.read(fb)
            if len(buf) < fb:
                break
            t_cur = k / FPS
            just_cut = False
            while cut_ptr < len(cuts) and t_cur >= cuts[cut_ptr]:
                just_cut = True
                cut_ptr += 1
            if just_cut:
                prev_gray = None  # Never measure mouth diff across a hard scene cut!
            fr = np.frombuffer(buf, np.uint8).reshape(sh, sw, 3).copy()
            gray = fr.mean(axis=2).astype(np.float32)
            faces = []
            for cx, cy, fw, fh in _detect_faces_bgr(fr):
                me = _mouth_energy(prev_gray, gray, (cx, cy, fw, fh))
                faces.append((cx * vw, cy * vh, fw * vw, fh * vh, me))
            samples.append((t_cur, faces))
            prev_gray = gray
            k += 1
    finally:
        _close_proc(p)

    n = max(1, len(samples))
    # Ignore tiny background/thumbnail faces (< 4.5% of frame height) when deciding track vs general
    real_samples = [
        (t, [c for c in f if c[3] >= vh * 0.045])
        for t, f in samples
    ]
    have = sum(1 for _, f in real_samples if f) / n
    two = sum(1 for _, f in real_samples if len(f) >= 2 and max(c[0] for c in f) - min(c[0] for c in f) > 0.22 * vw) / n
    three_plus = sum(1 for _, f in real_samples if len(f) >= 3) / n

    resolved = layout
    if layout == "auto":
        if hint_cat == "split" and two > 0.25:
            resolved = "split"
        elif three_plus > 0.45:
            resolved = "panel"
        elif two > 0.42:
            resolved = "split"
        elif have < 0.28:
            resolved = "general"
        else:
            resolved = "track"
    if resolved not in ("general", "vertical", "screencast") and have < 0.15:
        resolved = "general"
    info["layout"] = resolved

    if resolved == "track":
        cw = min(even(vh * 9 / 16), even(vw))
        safe_radius = 0.14 * cw
        cur = None
        pending_target = None
        pending_count = 0
        cut_idx = 0
        pts = []
        hook_faces: list[list[float]] = []

        # Per-side baseline normalization for active speaker mouth energy
        left_me = [c[4] for _, f in real_samples for c in f if c[0] < vw * 0.5]
        right_me = [c[4] for _, f in real_samples for c in f if c[0] >= vw * 0.5]
        l_p20, l_p80 = (float(np.percentile(left_me, 20)), float(np.percentile(left_me, 80))) if len(left_me) >= 4 else (0.0, 1.0)
        r_p20, r_p80 = (float(np.percentile(right_me, 20)), float(np.percentile(right_me, 80))) if len(right_me) >= 4 else (0.0, 1.0)

        for t, faces in real_samples:
            just_cut = False
            while cut_idx < len(cuts) and t >= cuts[cut_idx]:
                just_cut = True
                cut_idx += 1

            if faces:
                if len(faces) == 1:
                    tg = faces[0][0]
                else:
                    def _spk_score(c):
                        p20, p80 = (l_p20, l_p80) if c[0] < vw * 0.5 else (r_p20, r_p80)
                        norm_me = clamp((c[4] - p20) / max(1.0, p80 - p20), 0.0, 2.0)
                        prox = 1.0 - min(1.0, abs(c[0] - (cur if cur is not None else vw / 2)) / vw)
                        return (norm_me * 2.2 + 0.8) * (c[2] / vw) * (1.0 + 0.55 * prox)
                    tg = max(faces, key=_spk_score)[0]
            else:
                tg = cur if cur is not None else vw / 2.0

            if cur is None or just_cut:
                cur = tg
                pending_target, pending_count = None, 0
            elif abs(tg - cur) > safe_radius:
                if pending_target is not None and abs(tg - pending_target) < 0.18 * vw:
                    pending_count += 1
                else:
                    pending_target, pending_count = tg, 1
                if pending_count >= 3:
                    cur += (tg - cur) * 0.45
            else:
                pending_target, pending_count = None, 0
                cur += (tg - cur) * 0.15

            pts.append([round(t, 2), round(cur, 1)])

            # Project faces in hook window (first 3.5s) directly into the 9:16 tracked crop for hooks.py!
            if t <= 3.5 and faces:
                crop_x0 = clamp(cur - cw / 2.0, 0.0, max(0.0, vw - cw))
                for fx, fy, fw, fh, _ in faces:
                    nx0 = clamp((fx - fw * 0.65 - crop_x0) / max(1.0, cw), 0.0, 1.0)
                    nx1 = clamp((fx + fw * 0.65 - crop_x0) / max(1.0, cw), 0.0, 1.0)
                    ny0 = clamp((fy - fh * 1.05) / max(1.0, vh), 0.0, 1.0)
                    ny1 = clamp((fy + fh * 0.70) / max(1.0, vh), 0.0, 1.0)
                    if nx1 > nx0 + 0.04:
                        hook_faces.append([round(nx0, 3), round(ny0, 3), round(nx1, 3), round(ny1, 3)])

        info["track"] = _interpolate_track_30fps(pts, dur)
        info["hook_faces"] = hook_faces

    elif resolved == "split":
        L = [min(c[0] for c in f) for _, f in real_samples if len(f) >= 2]
        R = [max(c[0] for c in f) for _, f in real_samples if len(f) >= 2]
        if len(L) < 3:
            info["layout"] = "general"
        else:
            info["left"], info["right"] = float(np.median(L)), float(np.median(R))

    elif resolved == "panel":
        all_f = [sorted(f, key=lambda c: c[0]) for _, f in real_samples if len(f) >= 3]
        if not all_f:
            info["layout"] = "general"
        else:
            k_spk = 4 if sum(1 for f in all_f if len(f) >= 4) > len(all_f) * 0.4 else 3
            centers = [float(np.median([f[min(i, len(f) - 1)][0] for f in all_f])) for i in range(k_spk)]
            info["panel_centers"] = centers

    elif resolved == "screencast":
        fc = detect_gaming_facecam(src, start, end)
        if fc:
            info["webcam"] = fc
        else:
            P = [c for _, f in real_samples for c in f]
            if P:
                info["face"] = [float(np.median([p[i] for p in P])) for i in range(3)]
            else:
                info["layout"] = "general"

    return info


def graph(info: dict, cmd_path: Path, cmd_rel_name: str, W: int = 1080, H: int = 1920) -> tuple[str, int]:
    """Build Windows-safe FFmpeg filter_complex ending in [v]. Uses named crop@c to avoid sendcmd collisions."""
    L, vw, vh = info["layout"], info["vw"], info["vh"]

    if L == "vertical":
        return f"[0:v]fps=30,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[v]", 0

    if L == "pillarbox" and info.get("pillarbox"):
        cw, ch, cx, cy = info["pillarbox"]
        return (
            f"[0:v]fps=30,crop={cw}:{ch}:{cx}:{cy},"
            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[v]"
        ), 0

    if L == "override" and info.get("overrides"):
        cw = min(even(vh * W / H), even(vw))
        ovs = sorted(info["overrides"], key=lambda o: float(o.get("t", 0.0)))
        lines = []
        first_x = int(clamp(float(ovs[0].get("x", 0.5)) * vw - cw / 2, 0, vw - cw))
        for ov in ovs:
            t = max(0.0, float(ov.get("t", 0.0)))
            x = int(clamp(float(ov.get("x", 0.5)) * vw - cw / 2, 0, vw - cw))
            lines.append(f"{t:.3f} crop@c x {x};\n")
        cmd_path.write_text("".join(lines), encoding="utf-8")
        return f"[0:v]fps=30,sendcmd=f={cmd_rel_name},crop@c={cw}:{vh}:{first_x}:0,scale={W}:{H}:flags=bicubic,setsar=1[v]", 0

    if L == "track":
        cw = min(even(vh * W / H), even(vw))
        if cw >= vw or not info.get("track"):
            L = "general"
        else:
            ev_h = even(vh)
            pts = info["track"]
            xs = [int(clamp(x - cw / 2.0, 0, vw - cw)) for _, x in pts]
            lines = []
            prev_x = None
            for (t, _), x in zip(pts, xs):
                if x != prev_x:
                    lines.append(f"{t:.3f} crop@c x {x};\n")
                    prev_x = x
            cmd_path.write_text("".join(lines) or f"0.000 crop@c x {xs[0]};\n", encoding="utf-8")
            return f"[0:v]fps=30,sendcmd=f={cmd_rel_name},crop@c={cw}:{ev_h}:{xs[0]}:0,scale={W}:{H}:flags=bicubic,setsar=1[v]", 0

    if L == "split" and "left" in info:
        # Cap each speaker's crop width to <= vw//2 so the two stacked halves NEVER overlap 42% horizontally!
        cw = min(even(vw // 2), even(vh * W / (H / 2.0)))
        ch = min(even(vh), even(cw * (H / 2.0) / W))
        cy = max(0, int((vh - ch) * 0.25))
        cr = lambda c: int(clamp(c - cw / 2.0, 0, vw - cw))
        return (
            f"[0:v]fps=30,split=2[a][b];"
            f"[a]crop={cw}:{ch}:{cr(info['left'])}:{cy},scale={W}:{H//2}:flags=bicubic,setsar=1[t];"
            f"[b]crop={cw}:{ch}:{cr(info['right'])}:{cy},scale={W}:{H//2}:flags=bicubic,setsar=1[u];"
            f"[t][u]vstack[v]"
        ), 0

    if L == "panel" and info.get("panel_centers"):
        centers = info["panel_centers"]
        tw, th = W // 2, H // 2
        cw = min(even(vh * tw / th), even(vw // 2))
        cr = lambda c: int(clamp(c - cw / 2.0, 0, vw - cw))
        if len(centers) >= 4:
            return (
                f"[0:v]fps=30,split=4[p0][p1][p2][p3];"
                f"[p0]crop={cw}:{vh}:{cr(centers[0])}:0,scale={tw}:{th},setsar=1[c0];"
                f"[p1]crop={cw}:{vh}:{cr(centers[1])}:0,scale={tw}:{th},setsar=1[c1];"
                f"[p2]crop={cw}:{vh}:{cr(centers[2])}:0,scale={tw}:{th},setsar=1[c2];"
                f"[p3]crop={cw}:{vh}:{cr(centers[3])}:0,scale={tw}:{th},setsar=1[c3];"
                f"[c0][c1]hstack[top];[c2][c3]hstack[bot];[top][bot]vstack[v]"
            ), 0
        return (
            f"[0:v]fps=30,split=4[p0][p1][p2][p3];"
            f"[p0]crop={cw}:{vh}:{cr(centers[0])}:0,scale={tw}:{th},setsar=1[c0];"
            f"[p1]crop={cw}:{vh}:{cr(centers[1])}:0,scale={tw}:{th},setsar=1[c1];"
            f"[p2]crop={cw}:{vh}:{cr(centers[2])}:0,scale={tw}:{th},setsar=1[c2];"
            f"[p3]scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:black,setsar=1[c3];"
            f"[c0][c1]hstack[top];[c2][c3]hstack[bot];[top][bot]vstack[v]"
        ), 0

    if L in ("gameplay", "gameplay_reference") and info.get("facecam"):
        fx, fy, fw, fh = info["facecam"]
        top_h = int(round(H * 400 / 1920))
        game_h = int(round(H * 1440 / 1920))
        cam_w = int(round(W * 620 / 1080))
        cam_x = (W - cam_w) // 2
        bw, bh = even(W // 4), even(H // 4)
        return (
            f"[0:v]split=3[bg0][game0][cam0];"
            f"[bg0]scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},"
            f"boxblur=15:4,scale={W}:{H},eq=brightness=-0.08:saturation=1.1,setsar=1[bg];"
            f"[game0]crop='min(iw,ih*3/4)':ih:(iw-ow)/2:0,scale={W}:{game_h},setsar=1[game];"
            f"[cam0]crop={fw}:{fh}:{fx}:{fy},scale={cam_w}:{top_h}:force_original_aspect_ratio=increase,crop={cam_w}:{top_h},setsar=1[cam];"
            f"[bg][game]overlay=0:{top_h}[withgame];"
            f"[withgame][cam]overlay={cam_x}:0[v]"
        ), top_h

    if L == "gameplay_pip" and info.get("facecam"):
        fx, fy, fw, fh = info["facecam"]
        pip_w = even(W * 0.36)
        pip_h = even(pip_w * fh / max(1, fw))
        # Position inside YouTube Shorts / Instagram Reels safe zone (clears top status bar) with crisp dual border!
        pad_r = int(round(32 * (W / 1080.0)))
        pad_t = int(round(108 * (W / 1080.0)))
        b1 = max(2, int(round(4 * (W / 1080.0))))
        b2 = max(2, int(round(4 * (W / 1080.0))))
        tot_b = (b1 + b2) * 2
        return (
            f"[0:v]split=2[base][fc];"
            f"[base]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[b];"
            f"[fc]crop={fw}:{fh}:{fx}:{fy},scale={pip_w}:{pip_h}:flags=bicubic,"
            f"pad=iw+{b1*2}:ih+{b1*2}:{b1}:{b1}:color=0xffffff@0.92,"
            f"pad=iw+{b2*2}:ih+{b2*2}:{b2}:{b2}:color=0x0b0b12@0.85,setsar=1[p];"
            f"[b][p]overlay={W - (pip_w + tot_b) - pad_r}:{pad_t}[v]"
        ), pad_t + pip_h + tot_b

    if L == "screencast" and (info.get("webcam") or "face" in info):
        # Keep screen crisp and prominent (never crash on ph <= 0, never blow webcam up 4x!)
        bw, bh = even(W // 4), even(H // 4)
        scr_h = min(even(H * 0.56), even(vh * W / max(1, vw)))
        if info.get("webcam"):
            fx, fy, fw, fh = info["webcam"]
            cam_w = even(W * 0.42)
            cam_h = min(even(H * 0.24), even(cam_w * fh / max(1, fw)))
            cam_y = even(H * 0.12)
            scr_y = cam_y + cam_h + even(H * 0.025)
            return (
                f"[0:v]fps=30,split=3[bg0][sc0][wc0];"
                f"[bg0]scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},boxblur=8:2,"
                f"scale={W}:{H},eq=brightness=-0.16:saturation=1.1,setsar=1[bg];"
                f"[sc0]scale={W}:{scr_h}:force_original_aspect_ratio=decrease,setsar=1[sc];"
                f"[wc0]crop={fw}:{fh}:{fx}:{fy},scale={cam_w}:{cam_h}:flags=bicubic,setsar=1[wc];"
                f"[bg][wc]overlay=(W-w)/2:{cam_y}[b1];"
                f"[b1][sc]overlay=(W-w)/2:{scr_y}[v]"
            ), cam_y + cam_h
        # Face-only screencast fallback -> proportional top presenter + large readable screen below
        cx, cy, fs = info["face"]
        ph = even(H * 0.32)
        sh = H - ph
        chp = min(even(vh), even(max(fs * 3.2, 260)))
        cwp = min(even(vw), even(chp * W / max(1, ph)))
        chp = min(even(vh), even(cwp * ph / W))
        x = int(clamp(cx - cwp / 2.0, 0, vw - cwp))
        y = int(clamp(cy - chp / 2.0, 0, vh - chp))
        return (
            f"[0:v]fps=30,split=2[p][s];"
            f"[p]crop={cwp}:{chp}:{x}:{y},scale={W}:{ph}:flags=bicubic,setsar=1[p2];"
            f"[s]scale={W}:{sh}:force_original_aspect_ratio=decrease,pad={W}:{sh}:(ow-iw)/2:(oh-ih)/2:0x0f0d0c,setsar=1[s2];"
            f"[p2][s2]vstack[v]"
        ), 0

    # Fast quarter-res blurred backdrop + centered 16:9 foreground (crisp full screen for tutorials/slides!)
    bw, bh = even(W // 4), even(H // 4)
    fg_h = min(even(H * 0.44), even(vh * W / max(1, vw)))
    return (
        f"[0:v]fps=30,split=2[a][b];"
        f"[a]scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},boxblur=8:2,"
        f"scale={W}:{H},eq=brightness=-0.14:saturation=1.10,setsar=1[bg];"
        f"[b]scale={W}:{fg_h}:force_original_aspect_ratio=decrease:flags=bicubic,setsar=1[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2[v]"
    ), 0
