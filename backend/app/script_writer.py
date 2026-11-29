"""Chief AI Script Writer & Multi-Agent Motion Choreographer.

Acts as the top-level Showrunner for ClipForge Motion Reels:
1. Genre & Style Intelligence: Routes any topic across 24 render engines (HyperFrames + Lemo-Core Reference DNA)
   using bundled craft rules (video-storytelling, vox-explainer, motion-showreel, auto-captions).
2. Bilingual Speech + Caption Precision: Generates authentic Devanagari Hindi TTS lines (with natural Latin
   tech loanwords for clean neural pronunciation) paired 1-to-1 with Roman Hinglish karaoke display captions.
3. Turnkey Asset & Card Orchestration: Automatically builds Visual Bibles, binds Wikimedia/Met CC0 archives,
   generates consistent 9:16 raster artwork, and choreographs camera, transitions, shot types, and SFX cues.
"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import re
import time
import uuid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from . import art_researcher, llm, motion, quota, roman

router = APIRouter(prefix="/api/scriptwriter", tags=["script_writer"])

VALID_STYLES = {
    "folk_katha", "kalamkari_epic", "myth_dossier", "code_tutorial",
    "framed_gallery", "topdown_poetic", "whiteboard_comic", "style_listicle", "cyber_tech",
    "swiss", "keynote", "investigation", "blueprint", "risograph", "crt", "editorial", "vox_paper",
    "kinetic", "neon", "glass", "poster", "clean", "gradient",
}

SHOWRUNNER_PRESETS = [
    {
        "id": "auto",
        "name": "Chief AI Auto-Direct (Best Engine)",
        "desc": "AI selects the exact genre, 24-style renderer, voice, captions, art bible & shot choreography.",
        "icon": "🧠",
        "engine_style": "auto",
        "genre": "adaptive",
        "voice": "hi-IN-MadhurNeural",
        "bg_music": "adaptive",
    },
    {
        "id": "story_mythology",
        "name": "Mythology & Cultural Epic",
        "desc": "Illuminated gold-leaf temples, shadow puppets, folk medallions & dramatic Devanagari stamps.",
        "icon": "🕉️",
        "engine_style": "kalamkari_epic",
        "genre": "mythology_epic",
        "voice": "hi-IN-MadhurNeural",
        "bg_music": "cinematic_ambient",
    },
    {
        "id": "doc_vox",
        "name": "Documentary / Vox Paper Collage",
        "desc": "Stepped cutout cards, halftone newsprint, source facts, dossier timelines & archive art.",
        "icon": "📰",
        "engine_style": "vox_paper",
        "genre": "documentary_explainer",
        "voice": "hi-IN-SwaraNeural",
        "bg_music": "documentary_pulse",
    },
    {
        "id": "explainer_3d",
        "name": "Whiteboard & Analogy ELI5",
        "desc": "Jargon strikethroughs, dynamic step diagrams, comparisons & high-retention Hinglish pills.",
        "icon": "✏️",
        "engine_style": "whiteboard_comic",
        "genre": "concept_explainer",
        "voice": "hi-IN-MadhurNeural",
        "bg_music": "lofi_beat",
    },
    {
        "id": "cyber_tech",
        "name": "Cybersecurity, AI & Code Tutorial",
        "desc": "Live terminal commands, dark tech HUD, countdown ring, workflow mockups & keyword CTAs.",
        "icon": "💻",
        "engine_style": "code_tutorial",
        "genre": "tech_tutorial",
        "voice": "hi-IN-MadhurNeural",
        "bg_music": "tech_synth",
    },
    {
        "id": "investigation",
        "name": "Dark Crime & Truth Investigation",
        "desc": "Redacted evidence files, crime pins, yellow highlighter reveals & dramatic suspense pacing.",
        "icon": "🕵️",
        "engine_style": "investigation",
        "genre": "investigative_case",
        "voice": "hi-IN-MadhurNeural",
        "bg_music": "dark_tension",
    },
    {
        "id": "minimal_apple",
        "name": "Apple Keynote / SaaS Launch",
        "desc": "Obsidian glass canvas, rolling metrics, sharp contrast framing & kinetic spotlight beats.",
        "icon": "🍏",
        "engine_style": "keynote",
        "genre": "product_keynote",
        "voice": "en-IN-PrabhatNeural",
        "bg_music": "minimal_piano",
    },
    {
        "id": "vector_motion",
        "name": "Kinetic Pop & Viral Listicle",
        "desc": "High-speed HyperFrames word bounces, GSAP Motion Cards, counters & split checklists.",
        "icon": "⚡",
        "engine_style": "kinetic",
        "genre": "viral_listicle",
        "voice": "hi-IN-SwaraNeural",
        "bg_music": "upbeat_synth",
    },
    {
        "id": "blueprint",
        "name": "Engineering & Finance Blueprint",
        "desc": "CAD cyan grid, technical architecture diagrams, counters & precision step progression.",
        "icon": "📐",
        "engine_style": "blueprint",
        "genre": "system_architecture",
        "voice": "hi-IN-MadhurNeural",
        "bg_music": "clean_electronic",
    },
    {
        "id": "poetic_miniature",
        "name": "Poetic Vignette & Art Showcase",
        "desc": "Top-down lantern/river poetry or museum miniature gallery framing with lyrical resonance.",
        "icon": "🏮",
        "engine_style": "topdown_poetic",
        "genre": "poetic_story",
        "voice": "hi-IN-SwaraNeural",
        "bg_music": "acoustic_ambient",
    },
]

STYLE_PRESET_MAP = {p["id"]: p for p in SHOWRUNNER_PRESETS}


class GenerateScriptRequest(BaseModel):
    topic: str
    duration: int = 45
    language: str = "hindi_hinglish"  # "hindi_hinglish" | "hindi" | "hinglish" | "english"
    tone: str = "dramatic"
    style_id: str = "auto"
    character_type: str = "2d_and_3d"
    cta_keyword: str = ""
    brand_handle: str = ""


class SendToStudioRequest(BaseModel):
    script: dict
    style_id: str = "auto"
    gender: str = "male"
    sfx_on: bool = True
    auto_assets: bool = True
    art_engine: str = "auto"


@router.get("/templates")
def get_templates():
    """Return all Chief Showrunner genre/style presets."""
    return {"templates": SHOWRUNNER_PRESETS, "presets_by_id": STYLE_PRESET_MAP}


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


def _norm_sfx(raw_sfx: str, scene_idx: int, shot_type: str) -> str:
    low = (raw_sfx or "").lower()
    for cue in ("thump", "rumble", "whoosh", "ding", "pop", "click", "clack"):
        if cue in low:
            return cue
    if "impact" in low or "bass" in low or "boom" in low or "drop" in low:
        return "thump"
    if "chime" in low or "bell" in low or "success" in low:
        return "ding"
    if "type" in low or "tick" in low or "mechanical" in low:
        return "click"
    if scene_idx == 0:
        return "thump"
    if shot_type in ("stat_counter", "comparison"):
        return "ding"
    return "whoosh"


def _norm_shot_type(raw_shot: str, scene: dict, idx: int, total: int) -> str:
    allowed = {"hero_art", "comparison", "diagram_flow", "stat_counter", "code_terminal", "kinetic_statement", "timeline", "cta_funnel"}
    s = (raw_shot or "").strip().lower().replace("-", "_").replace(" ", "_")
    if s in allowed:
        return s
    if idx == total - 1:
        return "cta_funnel"
    if str(scene.get("stat") or "").strip():
        return "stat_counter"
    body = str(scene.get("body") or "")
    if "->" in body or "⇄" in body:
        return "diagram_flow"
    if " vs " in (str(scene.get("headline") or "") + " " + body).lower():
        return "comparison"
    return "hero_art" if idx == 0 else "kinetic_statement"


def _pick_showrunner_plan(b: GenerateScriptRequest) -> dict:
    """Select genre, optimal 24-style renderer, skills chain, accent palette, and voice spec."""
    preset = STYLE_PRESET_MAP.get(b.style_id)
    chosen_style = preset["engine_style"] if preset and preset["engine_style"] != "auto" else ""
    if not chosen_style and b.style_id in VALID_STYLES:
        chosen_style = b.style_id

    dna = art_researcher.load_reference_dna()
    formats_summary = [
        {"id": f["id"], "label": f["label"], "language_pattern": f.get("language_pattern", "")}
        for f in (dna.get("core_viral_formats") or [])
    ]

    lang_key = (b.language or "hindi_hinglish").lower()
    default_gender = "female" if lang_key == "hindi" and b.tone in ("educational", "curiosity") else "male"
    if chosen_style in ("topdown_poetic", "framed_gallery", "vox_paper"):
        default_gender = "female"

    planner_prompt = f"""You are the Chief Showrunner & Creative Director for viral vertical 9:16 AI motion reels.
Analyze this brief deeply and choose the exact visual architecture BEFORE any dialogue is written.

Topic / Concept: {b.topic}
Target Duration: {b.duration}s
User Requested Language: {b.language}
Tone: {b.tone}
Character Preference: {b.character_type}
User Preset Hint: {b.style_id} (Resolved engine hint: {chosen_style or 'choose best from list below'})

Available 24 Motion Engines:
- Narrative / Visual Folklore: folk_katha, kalamkari_epic, myth_dossier, framed_gallery, topdown_poetic
- Tech / Tutorial / Listicle: code_tutorial, cyber_tech, whiteboard_comic, style_listicle, blueprint, crt
- Documentary / Editorial / Modern: vox_paper, investigation, editorial, keynote, swiss, risograph
- High-Energy Kinetic (HyperFrames GSAP + 406 Cards): kinetic, neon, glass, poster, clean, gradient

Reference Style DNA: {json.dumps(formats_summary, ensure_ascii=False)}

Return ONLY valid JSON:
{{
  "genre": "mythology_epic|documentary_explainer|tech_tutorial|cyber_alert|concept_explainer|investigative_case|product_keynote|finance_breakdown|history_biography|poetic_story|viral_listicle",
  "motion_style": "{chosen_style or 'best matching exact id from the 24 engines above'}",
  "accent_hex": "#RRGGBB high-contrast accent matching genre",
  "transition": "fade|slide|zoom|wipe",
  "voice_gender": "male|female",
  "speech_rate": "+4%|+8%|+10%",
  "persistent_world": "1 crisp sentence describing the recurring visual universe / motif linking Scene 0 to the finale",
  "visual_palette_note": "Exact aesthetic discipline: lighting, texture, contrast, background mood",
  "skill_chain": ["list 3-4 craft disciplines used, e.g. 'video-storytelling', 'vox-explainer', 'hindi-neural-tts', 'art-researcher'"],
  "research_facts": ["3-5 sharp verified real facts, numbers, mechanisms, dates, or story beats grounding this topic so script has ZERO fluff"],
  "caption_strategy": "Concise rule for on-screen captions (e.g. 'Hinglish 3-5 word karaoke punchlines with key Devanagari stamps')"
}}"""

    plan = llm.ask_json(planner_prompt, tier="bulk")
    if not isinstance(plan, dict):
        plan = {}

    style_out = str(plan.get("motion_style") or chosen_style or "vox_paper").strip()
    if chosen_style:
        style_out = chosen_style
    elif style_out not in VALID_STYLES:
        style_out = "whiteboard_comic" if b.style_id == "explainer_3d" else "vox_paper"

    accent = str(plan.get("accent_hex") or "").strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        accent = ""

    trans = str(plan.get("transition") or "fade").strip().lower()
    if trans not in ("fade", "slide", "zoom", "wipe"):
        trans = "fade"

    gender = "female" if str(plan.get("voice_gender") or default_gender).lower() == "female" else "male"
    rate = str(plan.get("speech_rate") or "+6%").strip()
    if not re.fullmatch(r"[+-]\d{1,2}%", rate):
        rate = "+6%"

    if lang_key in ("hindi", "hindi_hinglish", "hinglish"):
        voice_id = "hi-IN-SwaraNeural" if gender == "female" else "hi-IN-MadhurNeural"
    else:
        voice_id = "en-IN-NeerjaNeural" if gender == "female" else "en-IN-PrabhatNeural"

    return {
        "genre": str(plan.get("genre") or (preset["genre"] if preset else "documentary_explainer")),
        "motion_style": style_out,
        "accent": accent or None,
        "transition": trans,
        "voice_gender": gender,
        "voice_id": voice_id,
        "speech_rate": rate,
        "caption_mode": "hindi" if lang_key == "hindi" else ("english" if lang_key == "english" else "hinglish"),
        "persistent_world": str(plan.get("persistent_world") or f"Cohesive visual journey explaining {b.topic}"),
        "visual_palette_note": str(plan.get("visual_palette_note") or "High-contrast obsidian backdrop with luminous foreground diagrams"),
        "skill_chain": plan.get("skill_chain") or ["video-storytelling", "reference-dna", "hindi-neural-tts", "art-researcher"],
        "research_facts": plan.get("research_facts") or [],
        "caption_strategy": str(plan.get("caption_strategy") or "Clean voice-locked Hinglish captions"),
    }


def _language_contract(lang: str) -> str:
    k = (lang or "hindi_hinglish").lower()
    if k == "hindi_hinglish":
        return """BILINGUAL HINDI AUDIO + HINGLISH CAPTIONS CONTRACT (CRITICAL!):
- `say` (SPOKEN BY INDIAN HINDI VOICE TTS hi-IN-MadhurNeural / SwaraNeural):
  Write natural spoken conversational Hindi in CLEAN DEVANAGARI script, keeping ONLY English technical nouns, app names, or brand terms in exact English spelling (e.g., "क्या आपको पता है कि Dark Mode से OLED screen की 30% battery बचती है?"). NEVER spell Hindi words in English/Roman inside `say` (no "kya aapko"), because Hindi neural TTS mispronounces Roman Hindi!
- `caption` (SHOWN ON SCREEN AS HINGLISH KARAOKE SUBTITLES):
  Must be the EXACT word-for-word Hinglish (Roman script) equivalent of `say` (e.g., "Kya aapko pata hai ki Dark Mode se OLED screen ki 30% battery bachti hai?"). Keep close 1-to-1 pacing and natural Hindi-English mix.
- `headline`: Punchy Hinglish display title (3-6 words, impactful hook — NOT a full transcript copy).
- `stamp`: Optional 1-2 word Devanagari calligraphic impact badge (e.g. "असली सच", "रहस्य", "ZERO WATT") or crisp tag."""
    if k == "hinglish":
        return """NATURAL HINGLISH CONTRACT (CRITICAL!):
- `say`: Crisp, conversational Hinglish in Roman script matching spoken Indian speech word-for-word.
- `say_tts`: Clean Devanagari phonetic equivalent of `say` keeping English tech words in Latin script so Indian Hindi TTS pronounces every Hindi syllable cleanly without mangling words like "kyon", "samay", "aajkal"!
- `caption`: Exact same natural Hinglish words as `say` so karaoke highlights lock cleanly.
- `headline`: Punchy Hinglish display title (3-6 words)."""
    if k == "hindi":
        return """PURE HINDI DEVANAGARI CONTRACT:
- `say`, `caption`, `headline`, and `kicker` MUST be in crisp, expressive conversational Hindi Devanagari (preserving standard English nouns like AI/OLED/API in Latin inside `say` only if needed for clean pronunciation).
- `stamp`: Short poetic/impact Devanagari highlight."""
    return """PUNCHY ENGLISH CONTRACT:
- `say`, `caption`, `headline` in tight, natural high-retention English. Zero fluff filler."""


def _director_qc_scenes(raw_scenes: list[dict], dur: int, lang: str, plan: dict, cta_keyword: str) -> list[dict]:
    """Enforce pacing, shot diversity, Hinglish caption parity, safe lengths, and valid visual directives."""
    scenes = list(raw_scenes or [])
    if not scenes:
        raise ValueError("LLM returned zero scenes")

    # Normalize durations to sum cleanly to target dur
    for s in scenes:
        s["dur"] = max(2.2, min(9.5, float(s.get("dur") or 4.2)))
    tot = sum(s["dur"] for s in scenes)
    k = dur / tot if tot else 1.0
    for s in scenes:
        s["dur"] = round(max(2.2, s["dur"] * k), 1)
    diff = round(dur - sum(s["dur"] for s in scenes), 1)
    scenes[-1]["dur"] = round(max(2.2, scenes[-1]["dur"] + diff), 1)

    is_hindi_audio = lang.lower() in ("hindi_hinglish", "hindi", "hinglish")
    use_hinglish_cap = lang.lower() in ("hindi_hinglish", "hinglish")

    out: list[dict] = []
    prev_shot = ""
    for idx, s in enumerate(scenes):
        say_txt = str(s.get("say") or "").strip()
        say_tts = str(s.get("say_tts") or "").strip()
        cap_txt = str(s.get("caption") or "").strip()
        headline = str(s.get("headline") or "").strip()
        body = str(s.get("body") or "").strip()
        kicker = str(s.get("kicker") or "").strip()
        stat = str(s.get("stat") or "").strip()
        stamp = str(s.get("stamp") or "").strip()
        vis = str(s.get("visual_direction") or s.get("visual_prompt") or "").strip()

        # Repair caption parity if LLM left Devanagari in Hinglish caption or omitted caption
        if use_hinglish_cap:
            if not cap_txt:
                cap_txt = roman.to_roman(say_txt) if roman.has_devanagari(say_txt) else say_txt
            elif roman.has_devanagari(cap_txt):
                cap_txt = roman.to_roman(cap_txt)
            if roman.has_devanagari(headline):
                headline = roman.to_roman(headline)
            if roman.has_devanagari(body):
                body = roman.to_roman(body)
        else:
            if not cap_txt:
                cap_txt = say_txt

        # If Hinglish mode supplied Latin in say and Devanagari in say_tts, prefer say_tts for Edge-TTS!
        if lang.lower() == "hinglish" and not say_tts and not roman.has_devanagari(say_txt):
            say_tts = ""
        elif lang.lower() == "hindi_hinglish" and not say_tts:
            say_tts = say_txt

        shot_type = _norm_shot_type(str(s.get("shot_type") or ""), s, idx, len(scenes))
        # Enforce shot diversity so scenes never feel like repetitive identical cards
        if shot_type == prev_shot and idx not in (0, len(scenes) - 1):
            shot_type = "diagram_flow" if "->" in body else ("hero_art" if vis else "stat_counter")
        prev_shot = shot_type

        cam = _norm_camera_move(str(s.get("camera") or s.get("camera_move") or ("zoom_in" if idx % 2 == 0 else "pan_right")))
        sfx = _norm_sfx(str(s.get("sfx") or ""), idx, shot_type)
        asset_src = str(s.get("asset_source") or "").strip().lower()
        if asset_src not in ("generate_art", "archive_search", "procedural_canvas", "motion_card"):
            if shot_type == "hero_art":
                asset_src = "archive_search" if plan["genre"] in ("mythology_epic", "history_biography", "documentary_explainer") and idx % 2 == 1 else "generate_art"
            elif plan["motion_style"] in ("kinetic", "neon", "glass", "poster", "clean", "gradient") and shot_type in ("comparison", "timeline", "stat_counter"):
                asset_src = "motion_card"
            else:
                asset_src = "generate_art" if idx % 2 == 0 else "procedural_canvas"

        # Trim verbose on-screen headline/body cleanly without cutting mid-word
        hw = headline.split()
        if len(hw) > 9:
            headline = " ".join(hw[:8])
        bw = body.split()
        if len(bw) > 18:
            body = " ".join(bw[:16])

        # Clean visual direction prompt
        if not vis:
            vis = f"{plan.get('visual_palette_note', 'Cinematic dark studio')} illustrating: {headline}. Vertical 9:16 framing, clean negative space top and bottom, no text."

        out.append({
            "id": idx,
            "dur": float(s["dur"]),
            "shot_type": shot_type,
            "kicker": kicker[:34],
            "headline": headline or f"Scene {idx + 1}",
            "body": body,
            "stat": stat[:16],
            "stamp": stamp[:24],
            "say": say_txt,
            "say_tts": say_tts or (say_txt if is_hindi_audio else ""),
            "caption": cap_txt,
            "visual_direction": vis,
            "visual_prompt": vis,
            "asset_source": asset_src,
            "camera": cam,
            "camera_move": cam,
            "transition": str(s.get("transition") or plan.get("transition") or "fade"),
            "sfx": sfx,
            "cta_keyword": str(s.get("cta_keyword") or (cta_keyword if idx == len(scenes) - 1 else "")),
        })
    return out


@router.post("/generate")
def generate_motion_script(b: GenerateScriptRequest):
    """Chief Showrunner: Plan genre/style/facts -> Choreograph Hindi Audio + Hinglish Captions -> QC Scenes."""
    dur = max(18, min(90, int(b.duration)))
    num_scenes = max(4, min(14, round(dur / 4.2)))

    try:
        plan = _pick_showrunner_plan(b)
        lang_contract = _language_contract(b.language)
        facts_txt = "\n".join(f"- {f}" for f in (plan.get("research_facts") or [])) or "- Anchor every claim to concrete facts or vivid analogies."

        choreo_prompt = f"""You are the Chief Motion-Graphics Director & Choreographer writing a scroll-stopping 9:16 Reel.
Topic: {b.topic}
Target Length: {dur} seconds across EXACTLY {num_scenes} dynamic beats (avg ~{round(dur / num_scenes, 1)}s per beat).
Selected Visual Style: {plan['motion_style']} (Genre: {plan['genre']})
Persistent Visual World: {plan['persistent_world']}
Tone: {b.tone} | Character Spec: {b.character_type}
CTA Keyword (use on final beat if relevant): {b.cta_keyword or '(smart engagement CTA)'}

Grounded Facts / Beats to Use:
{facts_txt}

{lang_contract}

CHOREOGRAPHY & ANTI-SLOP RULES:
1. Scene 0 MUST open mid-tension or with a shocking contrast/question — NEVER "Aaj hum baat karenge...".
2. Vary shot architecture across consecutive scenes (`hero_art`, `comparison`, `diagram_flow`, `stat_counter`, `code_terminal`, `timeline`, `kinetic_statement`, `cta_funnel`). NEVER repeat identical static layouts!
3. For `diagram_flow` scenes, format `body` as 3 crisp arrow steps: `INPUT -> TRANSFORM -> OUTPUT` (max 3 short tokens!).
4. For `comparison` scenes, format `body` cleanly as `OLD WAY vs NEW WAY`.
5. Keep `say` pacing tight at ~2.3 words/sec (`dur * 2.3` words max per scene) so voiceover breathes cleanly without robotic rushing!
6. NEVER put camera notes or "[pause]" inside `say` or `caption`. Put visual scene composition strictly inside `visual_direction` (in rich English art prompt style with ZERO text inside the image).

Return ONLY valid JSON:
{{
  "title": "Punchy 4-6 word reel title",
  "hook": "1-sentence open loop planted in Scene 0 and answered at payoff",
  "scenes": [
    {{
      "id": 0,
      "dur": 4.0,
      "shot_type": "hero_art|comparison|diagram_flow|stat_counter|code_terminal|kinetic_statement|timeline|cta_funnel",
      "kicker": "1-3 words tag",
      "headline": "3-6 high-impact display words",
      "body": "Optional concise proof, 3-step `A -> B -> C` flow, or `X vs Y` split (max 14 words)",
      "stat": "Hero number like 30% or 6M+ or empty",
      "stamp": "Short impactful Devanagari or 1-word badge (or empty)",
      "say": "Exact spoken voice-over script line",
      "caption": "Exact word-synced Hinglish/target display caption matching `say`",
      "visual_direction": "Rich 9:16 art prompt matching persistent world & style, NO text/watermarks inside image",
      "asset_source": "generate_art|archive_search|procedural_canvas|motion_card",
      "camera": "zoom_in|zoom_out|pan_left|pan_right|float",
      "sfx": "thump|whoosh|ding|pop|click|rumble"
    }}
  ]
}}"""

        script_json = llm.ask_json(choreo_prompt, tier="flagship")
        if not isinstance(script_json, dict) or not script_json.get("scenes"):
            raise ValueError("Invalid script format returned by Chief Showrunner LLM")

        scenes = _director_qc_scenes(script_json["scenes"], dur, b.language, plan, b.cta_keyword)
        # Ensure hindi_hinglish spoken `say` lines actually use Devanagari for hi-IN neural TTS if an overflow model emitted Latin
        if b.language.lower() == "hindi_hinglish" and sum(1 for s in scenes if not roman.has_devanagari(s.get("say", ""))) >= max(2, len(scenes) // 2):
            try:
                src_lines = [s.get("say", "") for s in scenes]
                conv = llm.ask_json(
                    "Rewrite each spoken Hinglish sentence into natural Hindi DEVANAGARI script for hi-IN-MadhurNeural voice TTS, "
                    "keeping ONLY English technical nouns/brands (UPI, NPCI, Visa, API, AI, percentage numbers) in exact Latin spelling so Hindi pronunciation is spotless. "
                    f"Return ONLY a JSON array of {len(src_lines)} strings matching order:\n{json.dumps(src_lines, ensure_ascii=False)}",
                    fast=True, expect_list=True,
                )
                if isinstance(conv, list) and len(conv) == len(scenes):
                    for s_item, dev_line in zip(scenes, conv):
                        dl = str(dev_line or "").strip()
                        if dl and roman.has_devanagari(dl):
                            if not s_item.get("caption"):
                                s_item["caption"] = s_item["say"]
                            s_item["say"] = dl
                            s_item["say_tts"] = dl
            except Exception:
                pass
        script_json["scenes"] = scenes
        script_json["duration"] = dur
        script_json["language"] = b.language
        script_json["style_id"] = b.style_id
        script_json["cta_keyword"] = b.cta_keyword
        script_json["brand_handle"] = b.brand_handle
        script_json["director_plan"] = plan
        return {"ok": True, "script": script_json, "director_plan": plan}
    except quota.QuotaPausedError as e:
        raise HTTPException(429, str(e)) from e
    except Exception as e:
        raise HTTPException(500, f"Script generation failed: {str(e)}") from e


def _pick_herk_card_for_scene(scene: dict, topic: str) -> tuple[str | None, dict]:
    """Find best matching 406 Herk/Vox/Kallaway GSAP card and fill its [data-slot] dictionary."""
    purpose_map = {
        "stat_counter": "counter",
        "comparison": "comparison",
        "timeline": "timeline",
        "diagram_flow": "diagram",
        "cta_funnel": "outro",
        "quote_proof": "quote",
    }
    purpose = purpose_map.get(scene.get("shot_type", ""), "all")
    q = f"{scene.get('headline', '')} {topic}".strip()
    lib = motion.motion_library(q="", style="all", purpose=purpose, limit=40)
    cards = lib.get("cards") or []
    if not cards and purpose != "all":
        lib = motion.motion_library(q="", style="all", purpose="all", limit=40)
        cards = lib.get("cards") or []
    if not cards:
        return None, {}
    chosen = cards[hash(q) % len(cards)]
    slots = {}
    for sl in (chosen.get("slots") or []):
        sl_l = sl.lower()
        if any(w in sl_l for w in ("stat", "num", "metric", "val", "pct")):
            slots[sl] = scene.get("stat") or "100%"
        elif any(w in sl_l for w in ("kicker", "tag", "label", "badge", "eyebrow")):
            slots[sl] = scene.get("kicker") or scene.get("stamp") or "KEY BEAT"
        elif any(w in sl_l for w in ("sub", "body", "desc", "detail", "note")):
            slots[sl] = scene.get("body") or scene.get("caption") or ""
        else:
            slots[sl] = scene.get("headline") or ""
    return chosen.get("id"), slots


def _orchestrate_scene_assets(pid: str, pr: dict, art_engine: str = "auto") -> dict:
    """Chief Asset Agent: Research Visual Bible -> Bind CC0 Archive References -> Generate 9:16 Scene Art -> Fill Motion Cards."""
    script = pr.get("script") or {}
    scenes = script.get("scenes") or []
    plan = pr.get("director_plan") or {}
    style_id = (pr.get("style") or {}).get("style") or plan.get("motion_style") or "vox_paper"
    aspect = "16:9" if style_id == "framed_gallery" else "9:16"
    topic = pr.get("brief") or script.get("title") or "Motion Reel"

    bible = {}
    try:
        bible = art_researcher.research_visual_direction(topic, plan.get("genre", "storytelling"), style_id, scenes)
        pr["art_bible"] = {
            "art_style_summary": bible.get("art_style_summary", ""),
            "palette": bible.get("palette", []),
            "lighting_mood": bible.get("lighting_mood", ""),
            "character_bible": bible.get("character_bible", []),
            "references_count": len(bible.get("references") or []),
        }
    except Exception:
        bible = {}

    palette = bible.get("palette") or ([plan["accent"]] if plan.get("accent") else None)
    bible_prompts = {int(sp.get("scene_index", -1)): sp for sp in (bible.get("scene_prompts") or []) if isinstance(sp, dict)}
    refs = list(bible.get("references") or [])
    is_hf_style = style_id in ("kinetic", "neon", "glass", "poster", "clean", "gradient")

    # Prioritize visual generation slots (up to 5 raster slots per reel to avoid stalling & rate spikes)
    gen_tasks: list[tuple[int, str, str]] = []
    used_ref_urls: set[str] = set()

    for i, s in enumerate(scenes):
        if i in bible_prompts and bible_prompts[i].get("visual_prompt"):
            s["visual_prompt"] = bible_prompts[i]["visual_prompt"]
        vp = (s.get("visual_prompt") or s.get("visual_direction") or s.get("headline") or "").strip()
        src_mode = s.get("asset_source") or "generate_art"

        if is_hf_style and src_mode == "motion_card":
            cid, cslots = _pick_herk_card_for_scene(s, topic)
            if cid:
                s["motion_card_id"] = cid
                s["card_slots"] = cslots
                s["art_engine"] = f"herk:{cid}"
                continue

        if src_mode == "procedural_canvas" and not (i == 0 and style_id in ("folk_katha", "kalamkari_epic", "myth_dossier", "vox_paper")):
            continue

        if src_mode == "archive_search" and refs:
            picked = next((r for r in refs if (r.get("full_url") or r.get("thumb_url")) not in used_ref_urls), None)
            if picked:
                u = picked.get("full_url") or picked.get("thumb_url")
                used_ref_urls.add(u)
                gen_tasks.append((i, vp, f"ref::{u}"))
                continue

        if len(gen_tasks) < 5:
            gen_tasks.append((i, vp, "raster"))

    asset_summary = {"generated": 0, "archived": 0, "cards": sum(1 for s in scenes if s.get("motion_card_id")), "errors": []}

    def _exec(item):
        idx, vp, kind = item
        if kind.startswith("ref::"):
            ref_url = kind[5:]
            try:
                res = art_researcher.download_reference_to_scene(pid, idx, ref_url)
                return idx, vp, res, True
            except Exception:
                pass
        res = art_researcher.generate_scene_asset(pid, idx, vp, style_id=style_id, engine=art_engine, palette=palette, aspect=aspect)
        return idx, vp, res, False

    if gen_tasks:
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = [ex.submit(_exec, t) for t in gen_tasks]
            try:
                for fut in as_completed(futs, timeout=38):
                    try:
                        idx, vp, res, is_ref = fut.result(timeout=2)
                        scenes[idx]["image_url"] = res["image_url"]
                        scenes[idx]["visual_prompt"] = vp
                        scenes[idx]["art_engine"] = res["engine"]
                        if is_ref:
                            asset_summary["archived"] += 1
                        else:
                            asset_summary["generated"] += 1
                    except Exception as e:
                        asset_summary["errors"].append(str(e)[:120])
            except Exception as e:
                asset_summary["errors"].append(f"asset deadline: {str(e)[:80]}")

    motion.save(pr)
    return asset_summary


@router.post("/send-to-studio")
def send_to_motion_studio(b: SendToStudioRequest):
    """Create a complete Studio project directly from Chief Showrunner script (with automated Visual Bible, Art & Cards)."""
    script = b.script
    if not isinstance(script, dict) or not script.get("scenes"):
        raise HTTPException(400, "Invalid script data")

    pid = uuid.uuid4().hex[:8]
    scenes = script.get("scenes", [])
    dur = int(script.get("duration", 45))
    lang = script.get("language", "hindi_hinglish")
    plan = script.get("director_plan") or {}

    LEGACY_MAP = {
        "story_mythology": "kalamkari_epic",
        "explainer_3d": "whiteboard_comic",
        "vector_motion": "kinetic",
        "minimal_apple": "keynote",
        "doc_vox": "vox_paper",
        "poetic_miniature": "topdown_poetic",
    }
    if b.style_id and b.style_id != "auto":
        motion_style = LEGACY_MAP.get(b.style_id, b.style_id if b.style_id in VALID_STYLES else plan.get("motion_style", "vox_paper"))
    else:
        motion_style = plan.get("motion_style") or "vox_paper"
    if motion_style not in VALID_STYLES:
        motion_style = "whiteboard_comic"

    formatted_scenes = []
    for idx, s in enumerate(scenes):
        vis = str(s.get("visual_direction") or s.get("visual_prompt") or "").strip()
        cam = _norm_camera_move(str(s.get("camera_move") or s.get("camera") or "zoom_in"))
        shot = _norm_shot_type(str(s.get("shot_type") or ""), s, idx, len(scenes))
        formatted_scenes.append({
            "id": s.get("id", idx),
            "dur": float(s.get("dur", 4.0)),
            "shot_type": shot,
            "kicker": str(s.get("kicker", "")),
            "headline": str(s.get("headline", "")),
            "body": str(s.get("body", "")),
            "stat": str(s.get("stat", "")),
            "stamp": str(s.get("stamp", "")),
            "say": str(s.get("say", "")),
            "say_tts": str(s.get("say_tts") or s.get("say") or ""),
            "caption": str(s.get("caption") or s.get("headline") or ""),
            "visual_prompt": vis,
            "asset_source": str(s.get("asset_source") or "generate_art"),
            "camera_move": cam,
            "camera": cam,
            "transition": str(s.get("transition") or plan.get("transition") or "fade"),
            "sfx": _norm_sfx(str(s.get("sfx") or ""), idx, shot),
            "cta_keyword": str(s.get("cta_keyword") or ""),
        })

    gender = plan.get("voice_gender") or ("female" if b.gender == "female" else "male")
    pr = {
        "id": pid,
        "brief": script.get("title", "Motion Reel"),
        "duration": dur,
        "lang": lang,
        "tone": script.get("tone", "dramatic"),
        "mode": "script",
        "voice": True,
        "gender": gender,
        "voice_spec": {
            "voice_id": plan.get("voice_id") or ("hi-IN-SwaraNeural" if gender == "female" else "hi-IN-MadhurNeural"),
            "rate": plan.get("speech_rate") or "+6%",
            "caption_mode": plan.get("caption_mode") or "hinglish",
        },
        "sfx_on": b.sfx_on,
        "status": "approved",
        "style": {
            "style": motion_style,
            "accent": plan.get("accent"),
            "transition": plan.get("transition") or "fade",
        },
        "niche_name": plan.get("genre", "").replace("_", " ").title(),
        "cta_keyword": script.get("cta_keyword", ""),
        "brand_handle": script.get("brand_handle", ""),
        "director_plan": plan,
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

    assets = {"generated": 0, "archived": 0, "cards": 0, "errors": []}
    if b.auto_assets:
        assets = _orchestrate_scene_assets(pid, pr, art_engine=b.art_engine)

    return {
        "ok": True,
        "project_id": pid,
        "motion_style": motion_style,
        "assets": assets,
        "message": "Chief Showrunner assembled script, visual bible & scene assets in Motion Studio!",
    }
