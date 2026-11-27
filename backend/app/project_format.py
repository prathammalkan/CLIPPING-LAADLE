"""Versioned project interchange file shared by all five production workflows."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def write_project(directory: Path, workflow: str, state: dict) -> None:
    tracks = {kind: [] for kind in ("video", "narration", "broll", "captions", "audio")}
    scenes = (state.get("script") or {}).get("scenes", []) if isinstance(state.get("script"), dict) else []
    cursor = 0.0
    for scene in scenes or state.get("beats") or []:
        duration = float(scene.get("dur") or 0)
        span = {"start": round(cursor, 3), "duration": duration}
        tracks["video"].append({**span, "scene": scene})
        if scene.get("say"):
            tracks["narration"].append({**span, "text": scene["say"]})
        if scene.get("_words") or scene.get("caption"):
            tracks["captions"].append({**span, "words": scene.get("_words", []), "text": scene.get("caption", "")})
        cursor += duration
    if not tracks["video"]:
        tracks["video"] = state.get("segments") or state.get("clips") or []
    tracks["broll"] = state.get("broll") or []
    if state.get("words"):
        tracks["captions"] = state["words"]
    if state.get("sfx_on"):
        tracks["audio"].append({"type": "scene-effects"})
    manifest = {"version": 1, "id": state["id"], "workflow": workflow,
                "tracks": tracks, "state": state}
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as temp:
        path = Path(temp.name)
        try:
            json.dump(manifest, temp, ensure_ascii=False)
        except Exception:
            temp.close()
            path.unlink(missing_ok=True)
            raise
    try:
        os.replace(path, directory / "clipforge.project.json")
    finally:
        path.unlink(missing_ok=True)

def read_project(legacy: Path, workflow: str) -> dict:
    """Load the current manifest, migrating older saves on first access."""
    manifest = legacy.with_name("clipforge.project.json")
    if manifest.exists() and (not legacy.exists() or manifest.stat().st_mtime_ns >= legacy.stat().st_mtime_ns):
        document = json.loads(manifest.read_text(encoding="utf-8"))
        if document.get("version") != 1 or document.get("workflow") != workflow:
            raise ValueError(f"Unsupported project manifest in {legacy.parent.name}")
        return document["state"]
    state = json.loads(legacy.read_text(encoding="utf-8"))
    write_project(legacy.parent, workflow, state)
    return state
