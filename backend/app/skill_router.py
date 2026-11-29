"""ClipForge Intelligent Skill Router & Functioning Multi-Skill Execution Hub.
Unifies all installed MIT/Apache/CC0 skills + engines so the PWA automatically knows WHAT TO USE WHEN:
- Smart Intent Router (auto-selects & chains the optimal skill + commercial license guardrail)
- Auto-Captions Pro (vocab proofreader, emphasis coloring, multi-lang timed SRT/VTT, TikTok/Reels/Shorts safe-zone review sheet)
- Herk Edit Kit (406 live-previewable Motion Cards + false-start/mistake detector)
- Vox Director (14 Narrative Arcs + anti-monotony camera rhythm + $0 Local Pillow->FFmpeg Paper-Collage Scrapbook renderer)
- Motion Graphics Skills (brand.md + MOTION.md generator for Niche Projects)
- OpenMotion (portable Motion.md shot-list exporter)
- Searchable Mega-Catalogs (39 installed skills, 703 Opus 5.5 viral prompts, 520 security-graded video skills)."""
from __future__ import annotations
import json
import math
import os
import re
import subprocess
import uuid
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from . import llm, motion as motion_mod
from .ffutils import DATA, safe_id

router = APIRouter(prefix="/api/skills", tags=["skill_router"])

ROOT_DIR = Path(__file__).resolve().parents[2]
SKILLS_DIR = ROOT_DIR / ".agents" / "skills"
EXT_DIR = ROOT_DIR / "extracted"
CATALOGS_DIR = EXT_DIR / "catalogs"
HERK_LIB = EXT_DIR / "herk-edit-kit" / "style-library"

# ---- 14 Proven Narrative Arcs + Anti-Monotony Camera Rhythms (MIT, distilled from Vox Director) ----
VOX_NARRATIVE_ARCS = [
    {"id": "hook_payoff", "name": "Hook → Payoff (Default Safest)", "when": "Any single viral idea, story, or explainer", "shape": "Hook (0-3s) → Context → Build → Payoff → Button", "cameras": ["zoom_in", "pan_right", "float", "zoom_out", "zoom_in", "pan_left", "zoom_out", "float"]},
    {"id": "myth_buster", "name": "Myth Buster", "when": "Correcting misconceptions, history/mythology facts", "shape": "Shock Fact First → The Myth → Expose Fallacy → Scripture/Proof → Payoff", "cameras": ["zoom_in", "pan_left", "zoom_out", "float", "zoom_in", "pan_right", "float"]},
    {"id": "timeline", "name": "Historical Timeline / Evolution", "when": "Evolution of X, historical journeys, eras", "shape": "Origin → Milestone 1 → Milestone 2 → Turning Point → Today → Takeaway", "cameras": ["pan_right", "pan_right", "pan_right", "zoom_in", "zoom_out", "float"]},
    {"id": "man_in_hole", "name": "Man in a Hole (Highest-Rated Arc)", "when": "Comebacks, case studies, transformations, legends", "shape": "Normal World → Fall/Curse → Deepest Struggle → Climb Out → Transformed", "cameras": ["float", "zoom_in", "pan_left", "zoom_out", "zoom_in", "pan_right", "float"]},
    {"id": "how_it_works", "name": "How It Works (Mechanism Explainer)", "when": "Tech, science, AI, finance, or system breakdown", "shape": "Hook → Simple Analogy → Step 1 → Step 2 → Step 3 → Benefit/CTA", "cameras": ["zoom_in", "float", "pan_right", "pan_left", "zoom_in", "zoom_out"]},
    {"id": "pas", "name": "Problem → Agitate → Solve (PAS)", "when": "Pain-aware product promos, creator offers, tutorials", "shape": "Problem → Agitate Stakes → Solve → Proof → CTA", "cameras": ["zoom_in", "float", "pan_right", "zoom_out", "zoom_in", "float"]},
    {"id": "bab", "name": "Before → After → Bridge (BAB)", "when": "When the transformed result sells better than the pain", "shape": "Before State → After Vision → The Bridge → CTA", "cameras": ["pan_left", "zoom_out", "zoom_in", "float"]},
    {"id": "aida", "name": "AIDA Funnel", "when": "Cold-audience paid ads & product launches", "shape": "Attention → Interest → Desire → Action", "cameras": ["zoom_in", "pan_right", "float", "zoom_out"]},
    {"id": "storybrand", "name": "StoryBrand (Viewer as Hero)", "when": "Services, SaaS, creator communities", "shape": "Hero Wants → Villain/Problem → Meets Guide → 3-Step Plan → Success", "cameras": ["zoom_in", "pan_left", "float", "pan_right", "zoom_out"]},
    {"id": "story_spine", "name": "Pixar Story Spine", "when": "Founder tales, brand missions, folklore", "shape": "Once… → Every day… → Until one day… → Because of that… → Until finally…", "cameras": ["float", "pan_right", "zoom_in", "pan_left", "zoom_out", "float"]},
    {"id": "origin", "name": "Origin Story", "when": "Why a deity/place/brand exists", "shape": "World → Spark → Leap → Struggle → Breakthrough → Legacy Today", "cameras": ["zoom_out", "zoom_in", "pan_right", "pan_left", "zoom_in", "float"]},
    {"id": "listicle", "name": "Rapid Listicle / Countdown", "when": "Top N styles, tools, habits, prompts", "shape": "Bold Promise → Item 1..N (fast cuts) → #1 Standout → Comment CTA", "cameras": ["pan_right", "pan_left", "pan_right", "pan_left", "zoom_in", "float"]},
    {"id": "three_act", "name": "Classic 3-Act Epic (60-90s)", "when": "Full mythological or documentary narratives", "shape": "Act I Setup → Act II Escalating Confrontation → Act III Resolution", "cameras": ["zoom_out", "zoom_in", "pan_right", "float", "zoom_in", "pan_left", "zoom_out"]},
    {"id": "story_circle", "name": "Dan Harmon Story Circle", "when": "Character-driven stories & creator vlogs", "shape": "Zone → Need → Go → Search → Find → Take → Return → Change", "cameras": ["float", "zoom_in", "pan_right", "pan_left", "zoom_in", "zoom_out", "pan_right", "float"]},
]


def _load_json_cached(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _parse_frontmatter(md_text: str) -> dict:
    m = re.match(r"^---\s*\r?\n([\s\S]*?)\r?\n---", md_text)
    if not m:
        return {}
    out = {}
    cur_key = None
    for line in m.group(1).splitlines():
        if re.match(r"^[a-zA-Z0-9_-]+\s*:", line):
            k, v = line.split(":", 1)
            cur_key = k.strip()
            v = v.strip().strip('"').strip("'")
            out[cur_key] = "" if v in (">-", "|", ">", "|-") else v
        elif cur_key and line.startswith("  "):
            out[cur_key] = (out.get(cur_key, "") + " " + line.strip()).strip()
    return out


# =========================================================================
# 1. INTELLIGENT SKILL ROUTER ("PWA KNOWS WHAT TO USE WHEN")
# =========================================================================

class RouteReq(BaseModel):
    prompt: str
    has_video: bool = False
    video_type: str = "none"  # none | talking_head | long_podcast | reference_reel | batch_folder
    commercial_mode: bool = True
    target_aspect: str = "9:16"
    duration: int = 45


@router.post("/route")
def route_task(b: RouteReq):
    """Deterministically analyze any user goal and recommend the exact optimal skill chain, studio tab,
    visual style, narrative arc, and commercial-license compliance."""
    q = (b.prompt or "").lower().strip()
    has_vid = b.has_video or b.video_type != "none"

    # Helper to build rich response
    def resp(primary, chain, tab, style, arc, why, steps, commercial_safe=True, license_note="MIT / Apache-2.0 — Commercial Safe ✅", action=None):
        return {
            "primary_skill": primary,
            "chained_skills": chain,
            "recommended_tab": tab,
            "recommended_style": style,
            "recommended_arc": arc,
            "commercial_safe": commercial_safe,
            "license_note": license_note,
            "why": why,
            "execution_steps": steps,
            "action": action or {"tab": tab, "style": style, "arc": arc},
        }

    # Route 0: Gameplay-to-Story / Gameplay Clipper Mode (word-boundary safe so 'coding' != 'cod')
    if re.search(r"\b(?:gameplay|game video|gta|minecraft|elden|valorant|fortnite|cod|bgmi|pubg|red dead|cyberpunk|playworld|gaming story)\b", q):
        return resp(
            primary={"id": "gameplay-clipper", "name": "Gameplay & Viral Clipper", "engine": "yt-dlp + Deno EJS + Groq Whisper + NVENC"},
            chain=["YouTube Heatmap + RMS Peak Mining", "Groq Whisper / Faster-Whisper STT", "Timely 9:16 Facecam + Gameplay Split", "Yellow Hinglish/English Karaoke Captions", "NVENC Export"],
            tab="clipper",
            style="timely",
            arc="man_in_hole",
            why="Turns YouTube or local gameplay streams into vertical 9:16 Shorts with top facecam, 3:4 gameplay, and yellow karaoke captions.",
            steps=[
                "Open Gameplay Clipper → Make Clips",
                "Paste your gameplay link or upload a video and choose Hinglish or English captions",
                "Select Timely Creation or Blur layout and click Make Clips",
            ],
            action={"tab": "clipper", "subtab": "new"},
        )

    # Route 1: Auto-Captions / Subtitles / Translation / Safe-Zone QA
    if any(k in q for k in ("caption", "subtitle", "srt", "vtt", "proofread", "translate subtitle", "tiktok safe", "button overlap")):
        return resp(
            primary={"id": "auto-captions-skill", "name": "Gameplay Clipper Captions & Safe Zones", "engine": "Python + Pillow + FFmpeg + Groq/Whisper"},
            chain=["Groq / Faster-Whisper Word Timestamps", "Hinglish / English Proofreader", "TikTok/Reels/Shorts Safe-Zone Overlay"],
            tab="clipper",
            style="hormozi",
            arc="hook_payoff",
            why="Generates word-locked ASS captions in 12 presets with live platform safe-zone overlay and multi-language proofreading.",
            steps=[
                "Open Gameplay Clipper → Make Clips",
                "Pick your caption language (Hinglish or English) and caption style",
                "Inspect clips with Safe Zones toggle before exporting or publishing",
            ],
            action={"tab": "clipper", "subtab": "new"},
        )

    # Route 2: Raw Talking-Head Editing / Mistake Cutting / Silence Removal
    if b.video_type == "talking_head" or any(k in q for k in ("cut mistake", "false start", "stutter", "retake", "raw recording", "talking head", "edit my footage", "silence", "b-roll")):
        return resp(
            primary={"id": "herk-edit-kit", "name": "AI Clipper + 406 Motion Cards", "engine": "Face Tracking + Stutter Clean + 406 Motion Cards"},
            chain=["Whisper Stutter Cleanup", "Active-Speaker Face Tracking", "406 Motion Cards Library", "Safe-Zone Captions"],
            tab="clipper",
            style="bounce",
            arc="hook_payoff",
            why="Automatically removes Whisper repetition stutters, tracks active faces in 9:16, and pairs with 406 animated motion cards.",
            steps=[
                "Upload your raw video in Gameplay Clipper for face-tracked 9:16 clips",
                "Or insert animated cards from Motion Studio → 406 Motion Cards",
            ],
            action={"tab": "clipper", "subtab": "new"},
        )

    # Route 3: Long-Form Podcast/YouTube Clipping
    if b.video_type == "long_podcast" or any(k in q for k in ("podcast", "youtube link", "long video", "viral clips", "twitch", "extract clips")):
        return resp(
            primary={"id": "clipforge-viral-clipper", "name": "Viral & Gameplay Clipper", "engine": "yt-dlp Heatmap + Groq Whisper + Brain + NVENC"},
            chain=["YouTube Heatmap + 2-Second Viral Hook Scorer", "Active-Speaker 9:16 Reframe", "Auto-Captions + Hook Banners", "NVENC Export"],
            tab="clipper",
            style="hormozi",
            arc="hook_payoff",
            why="Best for turning long YouTube videos or podcasts into multiple ranked vertical clips with AI hook scoring and face tracking.",
            steps=["Open Gameplay Clipper → Make Clips", "Paste YouTube URL or upload long video", "Switch to Deep mode for AI viral hook selection"],
            action={"tab": "clipper", "subtab": "new"},
        )

    # Route 4: Vox Paper-Collage / Scrapbook / Cutout Explainer
    if any(k in q for k in ("vox", "collage", "paper cut", "scrapbook", "cutout", "newspaper", "halftone", "torn paper")):
        return resp(
            primary={"id": "vox-director", "name": "Vox Paper Collage Motion Engine", "engine": "Motion Studio (vox_paper) + Edge-TTS + NVENC"},
            chain=["14 Narrative Arcs", "Automated Scene Art", "Vox Paper Collage Engine", "Edge-TTS / Kokoro VO"],
            tab="motion",
            style="vox_paper",
            arc="how_it_works",
            why="Turns beat scenes into torn-paper borders, halftone textures, scotch tape, and punchy condensed typography.",
            steps=[
                "Open Motion Studio → Motion Canvas Studio",
                "Enter your topic, approve scenes, and pick 'Vox Paper Collage'",
                "Render your 9:16 MP4 with synchronized narration and SFX",
            ],
            action={"tab": "motion", "subtab": "reels"},
        )

    # Route 5: Reference Video Cloning / Recreation
    if b.video_type == "reference_reel" or any(k in q for k in ("recreate", "clone video", "reference video", "remake", "motion.md", "copy style")):
        return resp(
            primary={"id": "reference-to-motion", "name": "AI Motion Script Writer & Studio", "engine": "Script Writer + Motion Canvas Studio"},
            chain=["Structured Scene Script", "Automated Scene Art", "Signature Reference Styles"],
            tab="motion",
            style="folk_katha",
            arc="hook_payoff",
            why="Generates a structured scene-by-scene breakdown and renders with reference-grade Canvas2D & HyperFrames styles.",
            steps=[
                "Open Motion Studio → AI Script Writer",
                "Generate your scene breakdown and send it directly to Motion Canvas Studio",
            ],
            action={"tab": "motion", "subtab": "scriptwriter"},
        )

    # Route 6: Product Launch, Apple Keynote, Animated Chart, Milestone, 3D Opener, Showreel
    if any(k in q for k in ("launch", "apple", "keynote", "chart", "data", "milestone", "followers", "3d", "opener", "showreel", "saas", "product demo", "newsletter", "gif")):
        sub_sk = "apple-launch-film" if "apple" in q or "keynote" in q else (
            "animated-chart" if "chart" in q or "data" in q else (
                "milestone-reveal" if "milestone" in q or "follower" in q else (
                    "title-sequence-3d" if "3d" in q or "opener" in q else "launch-video"
                )
            )
        )
        return resp(
            primary={"id": sub_sk, "name": f"Motion Reel Template: {sub_sk}", "engine": "Motion Canvas Studio + 406 Motion Cards"},
            chain=[sub_sk, "406 Live Motion Cards", "HyperFrames + GSAP / NVENC Render"],
            tab="motion",
            style="keynote" if "apple" in q or "keynote" in q else "code_tutorial",
            arc="aida" if "launch" in q else "how_it_works",
            why="Builds crisp kinetic typography, charts, and launch cards with zero clutter and GPU-accelerated video rendering.",
            steps=[
                "Open Motion Studio → Motion Canvas Studio or browse 406 Motion Cards",
                "Enter your topic, pick a visual style, and preview live",
                "Render final 9:16 MP4 with Voiceover + SFX",
            ],
            action={"tab": "motion", "subtab": "reels"},
        )

    # Route 7: Long-Form 16:9 YouTube Explainer (2-8 min)
    if b.duration >= 120 or b.target_aspect == "16:9" or any(k in q for k in ("long-form", "long form", "5 minute", "5-minute", "youtube explainer", "deep dive", "deep-dive", "documentary")):
        return resp(
            primary={"id": "motion-scriptwriter", "name": "AI Script Writer + Motion Studio", "engine": "Gemini Script Writer + Motion Canvas Studio"},
            chain=["Structured Multi-Scene Breakdown", "Automated Visual Research", "Edge-TTS / Kokoro VO", "NVENC Export"],
            tab="motion",
            style="myth_dossier",
            arc="three_act",
            why="Uses 100% commercial-safe MIT engines with structured multi-act storytelling and automated scene art.",
            steps=["Open Motion Studio → AI Script Writer", "Generate scene breakdown and send to Motion Canvas Studio"],
            action={"tab": "motion", "subtab": "scriptwriter"},
        )

    # Route 8: Pro Color Grading / LUTs / Premiere & DaVinci Export
    if any(k in q for k in ("color grade", "lut", "cube", "premiere", "davinci", "final cut", "fcpxml", "override", "openfilm")):
        return resp(
            primary={"id": "openfilm", "name": "Motion Reels (OpenFilm Compatible)", "engine": "window.film.frame(t) Protocol"},
            chain=["Motion Reels HTML Export", "LUT Color Grading", "Premiere / Resolve XML"],
            tab="motion",
            style="editorial",
            arc="hook_payoff",
            why="Every Motion Reel composition exposes `window.film.frame(t)` for clean external color grading and NLE export.",
            steps=["Open Motion Studio → Motion Canvas Studio", "Build composition and export your graded MP4"],
            action={"tab": "motion", "subtab": "reels"},
        )

    # Route 9 (Default Best Route): 9:16 Viral Motion Reels
    style = "whiteboard_comic"
    arc = "hook_payoff"
    if re.search(r"\b(?:myth|katha|ram|shiva|bhairav|shani|hanuman|asura|hindu|history|legend|mythology)\b", q):
        style = "kalamkari_epic" if re.search(r"\b(?:ram|epic|hanuman|patala|ring)\b", q) else ("myth_dossier" if re.search(r"\bvs\b|fact", q) else "folk_katha")
        arc = "myth_buster" if re.search(r"\bvs\b|myth", q) else "man_in_hole"
    elif re.search(r"\b(?:code|coding|ai|claude|tutorial|step|prompt|workflow)\b", q):
        style = "code_tutorial"
        arc = "how_it_works"
    elif re.search(r"\b(?:eli5|explain like|whiteboard|simple|funny|comedy|api)\b", q):
        style = "whiteboard_comic"
        arc = "how_it_works"
    elif re.search(r"\b(?:mughal|poetry|song|music|aesthetic|miniature)\b", q):
        style = "framed_gallery"
        arc = "story_spine"
    elif re.search(r"\b(?:top|10|5|list|styles|tools)\b", q):
        style = "style_listicle"
        arc = "listicle"

    return resp(
        primary={"id": "clipforge-motion-studio", "name": f"AI Script Writer + Motion Studio ({style})", "engine": "Canvas2D + Edge-TTS + Art Researcher"},
        chain=[f"{arc} Narrative Arc", "Automated Scene Art", "Edge-TTS / Kokoro VO", f"Motion Engine ({style})"],
        tab="motion",
        style=style,
        arc=arc,
        why=f"Fastest deterministic 9:16 workflow (`{style}` + `{arc}` arc) with automated scene art and voiceover.",
        steps=[
            "Open Motion Studio → AI Script Writer",
            "Generate a viral script and click Send to Motion Studio",
            "Auto-generate artwork and render your final 9:16 MP4",
        ],
        action={"tab": "motion", "subtab": "scriptwriter", "style": style, "arc": arc},
    )


# =========================================================================
# 2. AUTO-CAPTIONS PRO LAB (Proofreader, Multi-Lang SRT/VTT, Safe-Zone Sheet)
# =========================================================================

class ProofreadReq(BaseModel):
    transcript: str
    vocab: list[str] = []
    remove_fillers: bool = True
    language: str = "en"


@router.post("/captions/proofread")
def captions_proofread(b: ProofreadReq):
    """Proofread transcript using Auto-Captions Skill rules: fix brand/name spelling from vocab, format numbers,
    strip filler words (um/uh), and pick 1-2 payoff emphasis words per line."""
    if not b.transcript.strip():
        raise HTTPException(400, "Transcript text is required")
    prompt = f"""You are the Auto-Captions Pro Proofreader (following auto-captions-skill rules).
Strict commitments:
1. NEVER reword what the speaker said — only fix transcription errors, spelling of vocab names/brands, punctuation, and number formatting (write numbers as digits e.g. 17,500).
2. Remove filler sounds (um, uh, like-stutters) if remove_fillers={b.remove_fillers}.
3. For each caption line (max 42 chars per line, never end a line on 'the'/'of'/'a'/'to'), pick 1-2 payoff 'emphasis' words (numbers, names, hooks) to highlight in accent color.

Custom Vocab (must be spelled exactly): {json.dumps(b.vocab, ensure_ascii=False)}
Language: {b.language}
Raw Transcript:
{b.transcript[:6000]}

Return ONLY valid JSON:
{{
  "corrected_text": "full cleaned transcript",
  "fixes": [{{"from": "wrong word", "to": "fixed word", "reason": "vocab|number|filler|spelling"}}],
  "caption_chunks": [{{"line": "clean readable caption chunk", "emphasis": ["word1"]}}]
}}"""
    return llm.ask_json(prompt)


class TranslateCaptionsReq(BaseModel):
    segments: list[dict]  # [{"s": 0.0, "e": 2.4, "text": "..."}]
    target_lang: str = "Hindi"
    keep_vocab: list[str] = []


def _fmt_ts(sec: float, vtt: bool = False) -> str:
    ms = max(0, int(round(sec * 1000)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    sep = "." if vtt else ","
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


@router.post("/captions/translate")
def captions_translate(b: TranslateCaptionsReq):
    """Translate timed segments into any target language preserving exact timestamps + write downloadable SRT/VTT/TXT."""
    if not b.segments:
        raise HTTPException(400, "At least one timed segment is required")
    prompt = f"""Translate these timed video subtitle cues into natural {b.target_lang}.
Keep each translated cue roughly the same spoken length as the original so timing stays synchronized.
Keep these brand/proper names intact: {json.dumps(b.keep_vocab, ensure_ascii=False)}
Input cues: {json.dumps(b.segments[:80], ensure_ascii=False)}
Return ONLY JSON: {{"segments": [{{"s": float, "e": float, "text": "translated cue"}}]}}"""
    res = llm.ask_json(prompt)
    segs = (res.get("segments") if isinstance(res, dict) else None) or b.segments

    out_dir = DATA / "captions_lab" / uuid.uuid4().hex[:8]
    out_dir.mkdir(parents=True, exist_ok=True)

    srt_lines, vtt_lines, txt_lines = [], ["WEBVTT", ""], []
    for i, sg in enumerate(segs, 1):
        s0, e0 = float(sg.get("s", 0)), float(sg.get("e", 2))
        t = str(sg.get("text") or "").strip()
        srt_lines.extend([str(i), f"{_fmt_ts(s0)} --> {_fmt_ts(e0)}", t, ""])
        vtt_lines.extend([f"{_fmt_ts(s0, True)} --> {_fmt_ts(e0, True)}", t, ""])
        txt_lines.append(t)

    (out_dir / "captions.srt").write_text("\n".join(srt_lines), encoding="utf-8")
    (out_dir / "captions.vtt").write_text("\n".join(vtt_lines), encoding="utf-8")
    (out_dir / "transcript.txt").write_text("\n".join(txt_lines), encoding="utf-8")

    rel = out_dir.name
    return {
        "ok": True,
        "target_lang": b.target_lang,
        "segments": segs,
        "srt_url": f"/media/captions_lab/{rel}/captions.srt",
        "vtt_url": f"/media/captions_lab/{rel}/captions.vtt",
        "txt_url": f"/media/captions_lab/{rel}/transcript.txt",
    }


class SafeZoneReq(BaseModel):
    media_path: str = ""  # optional /media/... path; blank renders a clean 9:16 sample frame
    caption_sample: str = "CAPTION INSIDE SAFE ZONE"
    position_pct: float = 0.62
    timestamp_s: float = 2.0


@router.post("/captions/safezone-review")
def captions_safezone_review(b: SafeZoneReq):
    """Render a 3-panel Platform Safe-Zone Review Sheet (TikTok | Instagram Reels | YouTube Shorts)
    with real UI button zones drawn on top of the video frame (or a clean 9:16 sample frame if blank)."""
    from PIL import Image, ImageDraw, ImageFont

    out_dir = DATA / "captions_lab"
    out_dir.mkdir(parents=True, exist_ok=True)
    rel = str(b.media_path or "").strip()

    if not rel:
        base_im = Image.new("RGB", (360, 640), (22, 24, 34))
        gdr = ImageDraw.Draw(base_im)
        for y in range(640):
            c = int(18 + (y / 640) * 26)
            gdr.line([(0, y), (360, y)], fill=(c, c + 3, c + 14))
        gdr.ellipse([90, 140, 270, 320], fill=(42, 46, 68), outline=(99, 102, 241), width=2)
    else:
        if not rel.startswith("/media/"):
            raise HTTPException(400, "media_path must start with /media/")
        src = (DATA / rel[len("/media/"):]).resolve()
        try:
            src.relative_to(DATA.resolve())
        except ValueError:
            raise HTTPException(400, "Invalid media path")
        if not src.exists():
            raise HTTPException(404, "Video/image file not found")

        frame_jpg = out_dir / f"frame_{uuid.uuid4().hex[:6]}.jpg"
        if src.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            base_im = Image.open(src).convert("RGB")
        else:
            from .ffutils import ffprobe_duration
            vid_dur = ffprobe_duration(src)
            ss = max(0.0, min(max(0.0, vid_dur - 0.2), float(b.timestamp_s))) if vid_dur > 0 else max(0.0, float(b.timestamp_s))
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.2f}", "-i", str(src), "-frames:v", "1", "-q:v", "2", str(frame_jpg)],
                check=True, capture_output=True, timeout=20,
            )
            if not frame_jpg.exists():
                raise HTTPException(422, "Could not extract video frame for safezone preview")
            base_im = Image.open(frame_jpg).convert("RGB")
            frame_jpg.unlink(missing_ok=True)

    tw, th = 360, 640
    base_im = base_im.resize((tw, th), Image.Resampling.LANCZOS)
    sheet = Image.new("RGB", (tw * 3 + 24, th + 48), (14, 15, 20))
    draw = ImageDraw.Draw(sheet, "RGBA")

    fonts_dir = ROOT_DIR / "assets" / "fonts"
    try:
        bold_p = fonts_dir / "Poppins-ExtraBold.ttf"
        reg_p = fonts_dir / "Inter-Variable.ttf"
        f_title = ImageFont.truetype(str(bold_p), 18) if bold_p.exists() else ImageFont.load_default()
        f_cap = ImageFont.truetype(str(bold_p), 22) if bold_p.exists() else ImageFont.load_default()
        f_sm = ImageFont.truetype(str(reg_p), 10) if reg_p.exists() else ImageFont.load_default()
    except Exception:
        f_title = f_cap = f_sm = ImageFont.load_default()

    platforms = [
        ("TikTok UI Safe-Zone", (255, 45, 85, 110), 0.78, 0.82),
        ("Instagram Reels Safe-Zone", (225, 48, 108, 110), 0.80, 0.83),
        ("YouTube Shorts Safe-Zone", (255, 0, 0, 110), 0.76, 0.81),
    ]
    for idx, (label, col, bot_frac, right_frac) in enumerate(platforms):
        x0 = 6 + idx * (tw + 6)
        y0 = 38
        sheet.paste(base_im, (x0, y0))
        draw.text((x0 + 10, 10), label, fill=(245, 245, 250), font=f_title)
        # Top status/search danger zone
        draw.rectangle([x0, y0, x0 + tw, y0 + int(th * 0.11)], fill=(255, 80, 80, 70))
        # Right button column danger zone
        draw.rectangle([x0 + int(tw * right_frac), y0 + int(th * 0.42), x0 + tw, y0 + th], fill=col)
        # Bottom caption/handle danger zone
        draw.rectangle([x0, y0 + int(th * bot_frac), x0 + tw, y0 + th], fill=col)
        # Simulated right-side action buttons (ASCII-safe so Inter-Variable never renders tofu boxes)
        for bi, sym in enumerate(["LIKE", "CMT", "SHR", "SFX"]):
            cy = y0 + int(th * (0.48 + bi * 0.085))
            cx = x0 + int(tw * 0.91)
            draw.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=(20, 20, 24, 195), outline=(255, 255, 255, 210))
            sb = draw.textbbox((0, 0), sym, font=f_sm)
            draw.text((cx - (sb[2] - sb[0]) // 2, cy - (sb[3] - sb[1]) // 2), sym, fill=(255, 255, 255), font=f_sm)
        # Green Safe Zone box
        draw.rectangle([x0 + 14, y0 + int(th * 0.12), x0 + int(tw * (right_frac - 0.02)), y0 + int(th * (bot_frac - 0.02))], outline=(50, 235, 130, 220), width=2)
        # Draw sample caption at requested position_pct
        cap_y = y0 + int(th * max(0.10, min(0.92, b.position_pct)))
        txt = (b.caption_sample or "SAMPLE CAPTION")[:28]
        bbox = draw.textbbox((0, 0), txt, font=f_cap)
        tw_txt = bbox[2] - bbox[0]
        cx_txt = x0 + (tw - tw_txt) // 2
        draw.rounded_rectangle([cx_txt - 10, cap_y - 16, cx_txt + tw_txt + 10, cap_y + 18], radius=8, fill=(0, 0, 0, 185))
        draw.text((cx_txt, cap_y - 12), txt, fill=(255, 225, 60), font=f_cap)

    out_name = f"safezone_{uuid.uuid4().hex[:8]}.jpg"
    sheet.save(out_dir / out_name, quality=88)
    _prune_stale_files(out_dir, max_age_s=7200)
    return {"ok": True, "image_url": f"/media/captions_lab/{out_name}"}


def _prune_stale_files(folder: Path, max_age_s: int = 7200) -> None:
    """Silently delete temporary generated preview files older than max_age_s."""
    try:
        import time
        cutoff = time.time() - max_age_s
        for f in folder.iterdir():
            if f.is_file() and f.stat().st_mtime < cutoff:
                f.unlink(missing_ok=True)
    except Exception:
        pass


# =========================================================================
# 3. HERK EDIT KIT (406 LIVE MOTION CARDS + MISTAKE/STUTTER DETECTOR)
# =========================================================================

@router.get("/herk/cards")
def herk_cards(q: str = "", style: str = "all", tier: str = "all", purpose: str = "all", limit: int = 48):
    reg = _load_json_cached(HERK_LIB / "registry.json", {})
    styles = reg.get("styles") or []
    all_cards = []
    purposes = set()
    for st in styles:
        st_id = st.get("id", "")
        for c in st.get("cards") or []:
            purposes.add(c.get("purpose", "general"))
            all_cards.append({
                "id": c.get("id"),
                "style": st_id,
                "style_name": st.get("name", st_id),
                "tier": c.get("tier", "tier1"),
                "purpose": c.get("purpose", "general"),
                "file": c.get("file", ""),
                "slots": c.get("slots") or [],
                "duration": c.get("duration") or {},
                "palette": st.get("palette") or {},
            })

    ql = q.lower().strip()
    filtered = [
        c for c in all_cards
        if (style == "all" or c["style"] == style)
        and (tier == "all" or c["tier"] == tier)
        and (purpose == "all" or c["purpose"] == purpose)
        and (not ql or ql in (f"{c['id']} {c['style']} {c['purpose']} {' '.join(c['slots'])}").lower())
    ]
    return {
        "total": len(all_cards),
        "matched": len(filtered),
        "styles": [{"id": s.get("id"), "name": s.get("name"), "count": len(s.get("cards") or [])} for s in styles],
        "purposes": sorted(purposes),
        "cards": filtered[: max(1, min(120, limit))],
    }


@router.get("/herk/card-html/{card_id:path}")
def herk_card_html(card_id: str):
    """Serve any of the 406 Herk Motion Cards as live previewable HTML."""
    reg = _load_json_cached(HERK_LIB / "registry.json", {})
    target_file = None
    for st in reg.get("styles") or []:
        for c in st.get("cards") or []:
            if c.get("id") == card_id:
                target_file = c.get("file")
                break
    if not target_file:
        raise HTTPException(404, "Card not found")
    fp = (HERK_LIB / target_file).resolve()
    try:
        fp.relative_to(HERK_LIB.resolve())
    except ValueError:
        raise HTTPException(400, "Invalid card path")
    if not fp.exists():
        raise HTTPException(404, "Card HTML missing on disk")
    html = fp.read_text(encoding="utf-8", errors="replace")
    # Inject local GSAP path if card references CDN gsap so preview works offline too
    css = (fp.parent.parent.parent / "tokens.css").read_text(encoding="utf-8")
    html = re.sub(r'<link[^>]+href="[^"]*tokens\.css"[^>]*>', lambda _: f"<style>{css}</style>", html)
    html = re.sub(r"https://cdn\.jsdelivr\.net/npm/gsap@[^/]+/dist/gsap\.min\.js",
                  "/api/motion/assets/gsap.min.js", html)
    html = html.replace("</body>", """<script>
      const card = document.querySelector('[data-width][data-height]');
      function fit() {
        if (!card) return;
        const scale = Math.min(innerWidth / Number(card.dataset.width), innerHeight / Number(card.dataset.height));
        card.style.transformOrigin = 'top left';
        card.style.transform = 'scale(' + scale + ')';
      }
      fit(); addEventListener('resize', fit);
      Object.values(window.__timelines || {}).forEach(t => t.repeat(-1).play(0));
    </script></body>""")
    return HTMLResponse(html)


class MistakeReq(BaseModel):
    transcript: str
    segments: list[dict] = []  # optional [{"s": 0.0, "e": 2.5, "text": "..."}]


@router.post("/herk/detect-mistakes")
def herk_detect_mistakes(b: MistakeReq):
    """Herk Edit Kit `cut-mistakes` engine: detect false starts, repeated takes, stutters, and verbal resets."""
    if not b.transcript.strip() and not b.segments:
        raise HTTPException(400, "Provide transcript or timed segments")
    prompt = f"""You are Herk Edit Kit's `cut-mistakes` video editor.
Analyze this raw talking-head recording transcript/segments and identify ONLY genuine recording mistakes:
- False starts ("So today we are— wait let me restart. Today we're building...")
- Repeated takes of the same sentence (keep the BEST final take, mark earlier attempts for removal)
- Stutter/filler clusters ("um, uh, so like basically...")
NEVER delete real content, examples, or intentional emphasis.

Timed Segments (if available): {json.dumps(b.segments[:120], ensure_ascii=False)}
Full Transcript: {b.transcript[:6000]}

Return ONLY JSON:
{{
  "summary": "1-sentence diagnosis",
  "estimated_seconds_saved": float,
  "proposed_cuts": [{{"start": float, "end": float, "cut_text": "exact words to remove", "reason": "false_start|retake|stutter|filler", "keep_instead": "the clean take kept"}}],
  "cleaned_transcript": "final clean script after cuts"
}}"""
    return llm.ask_json(prompt)


# =========================================================================
# 4. VOX DIRECTOR (14 NARRATIVE ARCS + $0 LOCAL PAPER-COLLAGE SCRAPBOOK)
# =========================================================================

@router.get("/vox/arcs")
def vox_arcs():
    return {"count": len(VOX_NARRATIVE_ARCS), "arcs": VOX_NARRATIVE_ARCS}


class VoxRenderReq(BaseModel):
    fps: int = 30
    with_audio: bool = True


@router.post("/vox/scrapbook-render/{pid}")
def vox_scrapbook_render(pid: str, b: VoxRenderReq):
    """Render the paper composition with the motion service and preserve the export API."""
    import time

    project = motion_mod.load(pid)
    script = motion_mod._compose_project(project)
    scenes = script.get("scenes") or []
    if not scenes:
        raise HTTPException(400, "Motion project has no scenes")
    audio = None
    if b.with_audio:
        audio, scenes = motion_mod.make_audio(project, scenes, include_sfx=project.get("sfx_on", True))
        script["scenes"] = scenes
    job_id = motion_mod._start(pid, {
        "mode": "final", "project": script, "style": {"style": "vox_paper"},
        "fps": max(24, min(30, b.fps or 30)), "quality": "standard",
        "audio": str(audio) if audio else None,
    })
    deadline = time.monotonic() + 1200
    while time.monotonic() < deadline:
        result = motion_mod.job(job_id)
        if result.get("status") == "error":
            raise HTTPException(502, result.get("error") or "Paper composition failed")
        if result.get("status") == "done":
            motion_mod.finish(pid, {"file": result["file"]})
            return {"ok": True, "file": result["file"], "duration": sum(s["dur"] for s in scenes),
                    "engine": result.get("engine")}
        time.sleep(1)
    raise HTTPException(504, f"Render {job_id} is still pending")


# =========================================================================
# 5. BRAND INTAKE (brand.md + MOTION.md) & OPENMOTION Motion.md EXPORT
# =========================================================================

@router.post("/brand/generate")
def generate_brand_intake(b: dict):
    """Run Charlie Hills' `brand-intake` workflow to produce strict `brand.md` + `MOTION.md`."""
    name = b.get("name", "Project")
    niche = b.get("niche", "General")
    style_id = b.get("style_id", "minimal")
    prompt = f"""You are running the `brand-intake` motion design system skill:
Project: {name}
Niche: {niche}
Visual Style: {style_id}
Produce two crisp Markdown documents:
1. `brand_md`: Brand voice, audience, core promise, banned clichés, recurring proof/fact rules.
2. `motion_md`: Exact hex palette roles (bg/fg/accent), typography scale, pacing rhythm, easing curves, and BANNED DEFAULTS (no lazy typewriter text, no cheap purple-blue SaaS gradients, no empty frame 1).

Return ONLY JSON: {{"brand_md": str, "motion_md": str}}"""
    res = llm.ask_json(prompt)
    if not isinstance(res, dict):
        raise HTTPException(502, "Failed to generate brand intake")
    return {"ok": True, "brand_md": res.get("brand_md", ""), "motion_md": res.get("motion_md", "")}


@router.get("/motion-md/{pid}")
def export_motion_md(pid: str):
    """Export any ClipForge Motion Project to OpenMotion's portable `Motion.md` shot-by-shot spec."""
    pr = motion_mod.load(pid)
    sc = pr.get("script") or {}
    scenes = sc.get("scenes") or []
    lines = [
        f"# {sc.get('title') or pr.get('brief', 'ClipForge Reel')}",
        "",
        f"- **Format:** 1080×1920 (9:16) @ 30fps",
        f"- **Style Engine:** `{(pr.get('style') or {}).get('style', 'folk_katha')}`",
        f"- **Duration:** {sum(float(s.get('dur') or 4) for s in scenes):.1f}s ({len(scenes)} shots)",
        f"- **Voiceover:** `{pr.get('gender', 'none') if pr.get('voice') else 'none'}`",
        f"- **OpenFilm Protocol:** `window.film.frame(t)` compatible",
        "",
        "## Shot List",
        "",
    ]
    t = 0.0
    for i, s in enumerate(scenes, 1):
        d = float(s.get("dur") or 4)
        lines.extend([
            f"### Shot {i:02d} — {t:.1f}s → {t + d:.1f}s ({d:.1f}s)",
            f"- **Headline:** {s.get('headline', '')}",
            f"- **Kicker / Stat / Stamp:** `{s.get('kicker', '')}` | `{s.get('stat', '')}` | `{s.get('stamp', '')}`",
            f"- **Narration (VO):** {s.get('say', '')}",
            f"- **Visual Prompt:** {s.get('visual_prompt', '')}",
            f"- **Camera Move:** `{s.get('camera_move', 'zoom_in')}` · **SFX:** `{s.get('sfx_cue', 'whoosh')}`",
            f"- **Bound Asset:** `{s.get('image_url', 'procedural')}`",
            "",
        ])
        t += d
    return {"pid": pid, "motion_md": "\n".join(lines)}


# =========================================================================
# 6. MEGA-CATALOGS (39 Installed Skills, 703 Opus 5.5 Prompts, 520 Ecosystem)
# =========================================================================

@router.get("/catalog/installed")
def catalog_installed():
    manifest = _load_json_cached(CATALOGS_DIR / "installed_skills_manifest.json", [])
    meta_map = {m["id"]: m for m in manifest}
    items = []
    if SKILLS_DIR.exists():
        for d in sorted(SKILLS_DIR.iterdir()):
            sk_md = d / "SKILL.md"
            if not d.is_dir() or not sk_md.exists():
                continue
            fm = _parse_frontmatter(sk_md.read_text(encoding="utf-8", errors="replace"))
            info = meta_map.get(d.name, {})
            lic = info.get("license") or fm.get("license") or ("AGPL-3.0" if d.name == "voicestudio" else "Check SKILL.md")
            items.append({
                "id": d.name,
                "name": fm.get("name") or d.name,
                "description": (fm.get("description") or "")[:240],
                "category": info.get("category") or ("voiceover" if d.name == "voicestudio" else "film"),
                "license": lic,
                "commercial_safe": "noncommercial" not in lic.lower(),
                "path": f".agents/skills/{d.name}/SKILL.md",
            })
    return {"count": len(items), "skills": items}

