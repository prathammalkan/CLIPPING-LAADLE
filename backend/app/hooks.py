"""Face-safe, caption-safe, and UI-safe hook Y-placement (zero duplicate MediaPipe pass when reframed faces provided)."""
from __future__ import annotations
import subprocess
import numpy as np
from .reframe import _close_proc, _detect_faces_bgr

TOP_UI = 0.08
BOTTOM_UI = 0.78


def _detect_faces_norm(src: str, start: float, window: float = 3.5, samples: int = 5) -> list[tuple[float, float, float, float]]:
    """Fallback face sampling (only used when reframe didn't supply reframed_faces). Pipe-deadlock & leak safe."""
    sw, sh = 360, 640
    fb = sw * sh * 3
    fps = max(0.5, samples / max(1.0, window))
    p = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, start):.2f}", "-t", f"{window:.2f}",
         "-i", str(src), "-an", "-sn", "-vf", f"fps={fps:.2f},scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={sw}:{sh}",
         "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    boxes: list[tuple[float, float, float, float]] = []
    try:
        for _ in range(samples):
            buf = p.stdout.read(fb)
            if len(buf) < fb:
                break
            fr = np.frombuffer(buf, np.uint8).reshape(sh, sw, 3).copy()
            for cx, cy, fw, fh in _detect_faces_bgr(fr):
                x0 = max(0.0, cx - fw * 0.65)
                y0 = max(0.0, cy - fh * 1.05)
                x1 = min(1.0, cx + fw * 0.65)
                y1 = min(1.0, cy + fh * 0.70)
                boxes.append((x0, y0, x1, y1))
    finally:
        _close_proc(p)
    return boxes


def choose_hook_y(
    src: str | None,
    start: float,
    H: int = 1920,
    layout: str = "auto",
    caption_y_margin: int = 440,
    pip_bottom_px: int = 0,
    reframed_faces: list[list[float]] | None = None,
) -> int:
    """Choose optimal hook banner center Y in pixels, avoiding faces, captions, and PiP facecam."""
    if layout in ("gameplay", "gameplay_reference") and pip_bottom_px > 0:
        return min(int(H * 0.48), pip_bottom_px + int(H * 0.06))
    if layout == "screencast" and pip_bottom_px > 0:
        return int(H * 0.075)
    if layout in ("split", "panel"):
        # Sit cleanly near the top safe margin above top speaker's forehead (never over eyes at 0.14!)
        return int(H * 0.095)
    if layout in ("blur", "general"):
        # Cleanly above the 16:9 centered foreground band (which sits around 0.28..0.72)
        return int(H * 0.18)

    if reframed_faces:
        faces = [(float(b[0]), float(b[1]), float(b[2]), float(b[3])) for b in reframed_faces]
    else:
        faces = _detect_faces_norm(src, start) if src else []

    if not faces:
        return int(H * 0.20)

    cap_center = 1.0 - (caption_y_margin / max(1.0, float(H)))
    cap_band = (max(0.0, cap_center - 0.09), min(1.0, cap_center + 0.09))
    hook_h = 0.12

    best_y, best_cost = 0.20, 1e9
    for step in range(int(TOP_UI * 200), int((BOTTOM_UI - hook_h) * 200)):
        y_center = step / 200.0 + hook_h / 2.0
        hy0, hy1 = y_center - hook_h / 2.0, y_center + hook_h / 2.0
        cap_ov = max(0.0, min(hy1, cap_band[1]) - max(hy0, cap_band[0]))
        face_cost = 0.0
        for fx0, fy0, fx1, fy1 in faces:
            ov_y = max(0.0, min(hy1, fy1) - max(hy0, fy0))
            ov_x = max(0.0, min(0.92, fx1) - max(0.08, fx0))
            face_cost += (ov_y * ov_x) / max(1e-4, hook_h * 0.84)
        face_cost /= max(1, len(faces))
        cost = face_cost * 10.0 + cap_ov * 20.0 + 0.15 * abs(y_center - 0.20)
        if cost < best_cost:
            best_cost, best_y = cost, y_center

    return int(round(best_y * H))
