"""Script Writer Engine - Generates detailed, high-retention scene breakdowns for Motion Reel Studio.
Utilizes dynamic key rotation (3 Gemini + 3 Groq keys) to construct structured scenes with
voiceover, visual directions (2D/3D characters, vector layers), and camera flow.
"""
from __future__ import annotations
import uuid
import time
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from . import llm, motion, quota

router = APIRouter(prefix="/api/scriptwriter", tags=["script_writer"])

STYLE_TEMPLATES = {
    "story_mythology": {
        "label": "Mythological & Historical Story (Reference Spec)",
        "desc": "Layered 2D/3D character story animation with temples, dramatic skies, and narrative voice.",
        "default_voice": "hi-IN-MadhurNeural",
        "bg_music": "cinematic_ambient",
    },
    "explainer_3d": {
        "label": "3D Character Explainer (Reference Spec)",
        "desc": "Modern tech/concept explainer with 3D models, whiteboard diagrams, and conversational tone.",
        "default_voice": "hi-IN-MadhurNeural",
        "bg_music": "lofi_beat",
    },
    "vector_motion": {
        "label": "Vector Motion Graphics & Kinetic Type",
        "desc": "Snappy vector icons, kinetic typography, and fast-paced punchlines.",
        "default_voice": "hi-IN-SwaraNeural",
        "bg_music": "upbeat_synth",
    },
    "minimal_apple": {
        "label": "Minimal Clean / Apple Keynote",
        "desc": "Ultra-clean aesthetics, dark canvas, floating cards, and focused statistics.",
        "default_voice": "en-IN-PrabhatNeural",
        "bg_music": "minimal_piano",
    },
}


class GenerateScriptRequest(BaseModel):
    topic: str
    duration: int = 45  # 30, 45, or 60
    language: str = "hindi"  # "hindi", "hinglish", "english"
    tone: str = "dramatic"   # "dramatic", "educational", "curiosity", "mythological"
    style_id: str = "story_mythology"
    character_type: str = "2d_and_3d"  # "2d", "3d", "vector", "none"


class SendToStudioRequest(BaseModel):
    script: dict
    style_id: str = "story_mythology"
    gender: str = "male"
    sfx_on: bool = True


@router.get("/templates")
def get_templates():
    """Return available motion reel style templates."""
    return {"templates": STYLE_TEMPLATES}


@router.post("/generate")
def generate_motion_script(b: GenerateScriptRequest):
    """Generate structured, scene-by-scene script for motion reel studio."""
    dur = max(20, min(90, int(b.duration)))
    # Calculate scene count: average 4 to 5 seconds per scene
    num_scenes = max(4, min(14, round(dur / 4.8)))

    lang_instructions = {
        "hindi": "Language: Pure conversational Hindi in Devanagari script. Natural storytelling rhythm, no awkward robotic phrasing.",
        "hinglish": "Language: Natural modern Hinglish in Roman/Latin script (e.g. 'Dharti par jab Ram ka samay poora hua...'). Clear, authentic, engaging.",
        "english": "Language: Clear, punchy English with high-retention vocabulary.",
    }.get(b.language.lower(), "Language: Pure conversational Hindi in Devanagari script.")

    prompt = f"""You are a master motion-graphics reel director specializing in viral short-form animated storytelling.
Topic / Concept: {b.topic}
Total Video Length: {dur} seconds.
Target Scene Count: {num_scenes} scenes.
Style: {b.style_id} ({STYLE_TEMPLATES.get(b.style_id, {}).get('desc', '')})
Character Mode: {b.character_type} (include 2D/3D characters, vector backdrops, and props)
Tone: {b.tone}
{lang_instructions}

Produce a complete, scene-by-scene motion breakdown matching this exact JSON schema:
{{
  "title": "A short, viral 4-6 word title for the reel",
  "hook": "The opening curiosity hook in 1 sentence",
  "scenes": [
    {{
      "id": 0,
      "dur": 4.5,
      "kicker": "1-3 uppercase words tag (e.g. AYODHYA, THE REASON, SECRET)",
      "headline": "Punchy on-screen headline text (max 8 words)",
      "say": "Voiceover line to be spoken naturally by TTS (approx 2.2 words per second to fit duration)",
      "visual_direction": "Detailed visual description of character (2D/3D), background layers, and props",
      "camera": "Camera movement (e.g. slow zoom in, pan right, wide reveal, push forward)",
      "sfx": "SFX cue (e.g. whoosh, deep impact, bell, subtle chime, riser)"
    }}
  ]
}}

Rules:
1. Scene 0 MUST be a scroll-stopping hook (open loop, shock question, or dramatic moment).
2. The final scene MUST be an earned payoff / closing insight with call to action.
3. Scene durations must sum up exactly to approximately {dur} seconds.
4. Return ONLY the valid JSON object. No markdown preamble."""

    try:
        script_json = llm.ask_json(prompt)
        if not isinstance(script_json, dict) or "scenes" not in script_json:
            raise ValueError("Invalid script format returned by LLM")

        # Normalize scene durations so they cleanly total target duration
        scenes = script_json.get("scenes") or []
        for s in scenes:
            s["dur"] = max(2.5, float(s.get("dur") or 4.0))
        tot = sum(s["dur"] for s in scenes)
        k = dur / tot if tot else 1.0
        for s in scenes:
            s["dur"] = round(max(2.5, s["dur"] * k), 1)
        diff = round(dur - sum(s["dur"] for s in scenes), 1)
        if scenes:
            scenes[-1]["dur"] = round(max(2.5, scenes[-1]["dur"] + diff), 1)
            for idx, s in enumerate(scenes):
                s["id"] = idx

        script_json["scenes"] = scenes
        script_json["duration"] = dur
        script_json["language"] = b.language
        script_json["style_id"] = b.style_id
        return {"ok": True, "script": script_json}
    except quota.QuotaPausedError as e:
        raise HTTPException(429, str(e)) from e
    except Exception as e:
        raise HTTPException(500, f"Script generation failed: {str(e)}")


def _norm_camera_move(raw_cam: str) -> str:
    low = (raw_cam or "").lower()
    if "out" in low or "wide" in low or "pull" in low:
        return "zoom_out"
    if "left" in low:
        return "pan_left"
    if "right" in low or "pan" in low:
        return "pan_right"
    if "float" in low or "drift" in low or "static" in low:
        return "float"
    return "zoom_in"


@router.post("/send-to-studio")
def send_to_motion_studio(b: SendToStudioRequest):
    """Instantly create a Motion Project from the generated script."""
    script = b.script
    if not isinstance(script, dict) or not script.get("scenes"):
        raise HTTPException(400, "Invalid script data")

    pid = uuid.uuid4().hex[:8]
    scenes = script.get("scenes", [])
    dur = int(script.get("duration", 45))
    lang = script.get("language", "hindi")

    STYLE_MAP = {
        "story_mythology": "kalamkari_epic",
        "explainer_3d": "whiteboard_comic",
        "vector_motion": "kinetic",
        "minimal_apple": "keynote",
    }
    motion_style = STYLE_MAP.get(b.style_id, b.style_id or "kinetic")

    # Never copy internal visual_direction prompts into on-screen 'body' or duplicate kicker into 'stat'!
    formatted_scenes = []
    for s in scenes:
        vis = str(s.get("visual_direction", "")).strip()
        cam = _norm_camera_move(str(s.get("camera", "zoom_in")))
        formatted_scenes.append({
            "id": s.get("id", 0),
            "dur": float(s.get("dur", 4.0)),
            "kicker": str(s.get("kicker", "")),
            "headline": str(s.get("headline", "")),
            "say": str(s.get("say", "")),
            "body": str(s.get("body", "")),
            "visual_prompt": vis,
            "stat": str(s.get("stat", "")),
            "camera_move": cam,
            "camera": cam,
            "sfx": str(s.get("sfx", "whoosh")),
        })

    pr = {
        "id": pid,
        "brief": script.get("title", "Motion Reel"),
        "duration": dur,
        "lang": lang,
        "tone": "dramatic",
        "mode": "script",
        "voice": True,
        "gender": "male" if b.gender == "male" else "female",
        "sfx_on": b.sfx_on,
        "status": "script",
        "style": {"style": motion_style, "accent": None, "transition": "fade"},
        "script": {
            "title": script.get("title", "Motion Reel"),
            "hook": script.get("hook", ""),
            "scenes": formatted_scenes,
        },
        "style_id": b.style_id,
        "created": time.time(),
        "demos": [],
        "finals": [],
    }
    motion.save(pr)
    return {"ok": True, "project_id": pid, "message": "Project created in Motion Studio"}
