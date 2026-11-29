"""Automated Image Generation & Art Researcher for ClipForge Motion & Niche Studios.
Combines:
1. Art Style & Visual Bible Researcher (Gemini + Wikimedia Commons + Met Museum Open Access — 100% free, zero-key archives)
2. Multi-Backend Scene Visual Generator:
   - Legacy svg_art requests are migrated to raster image providers.
   - gemini_image: Native Gemini image generation via configured GEMINI_API_KEY
   - pollinations: Free Flux/SDXL 9:16 or 16:9 image generation saved locally
   - reference_media: Downloads & crops curated open-access archive artwork directly to scene slot"""
from __future__ import annotations
import base64
import json
import os
import re
import urllib.parse
import uuid
from pathlib import Path
import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from . import llm
from .ffutils import DATA, safe_id

router = APIRouter(prefix="/api/art", tags=["art_researcher"])
DNA_PATH = Path(__file__).with_name("reference_dna.json")
UA = {"User-Agent": "ClipForgeStudio/2.0 (https://github.com/prathammalkan/CLIPPING-LAADLE)"}


def load_reference_dna() -> dict:
    try:
        return json.loads(DNA_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"core_viral_formats": [], "ten_micro_animation_styles_from_71276": []}


def _search_wikimedia(query: str, limit: int = 6) -> list[dict]:
    """Search Wikimedia Commons for free/public-domain visual references & historical art."""
    if not query.strip():
        return []
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query.strip(),
        "gsrnamespace": "6",
        "gsrlimit": str(min(12, max(1, limit))),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": "900",
        "format": "json",
    }
    try:
        r = httpx.get("https://commons.wikimedia.org/w/api.php", params=params, headers=UA, timeout=12)
        if r.status_code != 200:
            return []
        pages = (r.json().get("query") or {}).get("pages") or {}
        items = []
        for p in pages.values():
            ii = (p.get("imageinfo") or [{}])[0]
            thumb = ii.get("thumburl") or ii.get("url")
            mime = str(ii.get("mime") or "")
            if not thumb or not mime.startswith("image/"):
                continue
            meta = ii.get("extmetadata") or {}
            lic = str((meta.get("LicenseShortName") or {}).get("value") or "Wikimedia Commons")
            desc = re.sub(r"<[^>]+>", "", str((meta.get("ImageDescription") or {}).get("value") or ""))[:140]
            items.append({
                "source": "Wikimedia Commons",
                "title": str(p.get("title") or "").replace("File:", ""),
                "thumb_url": thumb,
                "full_url": ii.get("url") or thumb,
                "width": ii.get("width") or 0,
                "height": ii.get("height") or 0,
                "license": lic,
                "description": desc.strip(),
            })
        return items[:limit]
    except Exception:
        return []


def _search_met_museum(query: str, limit: int = 4) -> list[dict]:
    """Search The Metropolitan Museum of Art Open Access API (CC0 public-domain miniature paintings, sculptures, art)."""
    if not query.strip():
        return []
    try:
        r = httpx.get(
            "https://collectionapi.metmuseum.org/public/collection/v1.1/search",
            params={"q": query, "hasImages": "true", "isPublicDomain": "true", "limit": str(min(10, limit * 2))},
            headers=UA,
            timeout=10,
        )
        if r.status_code != 200:
            return []
        payload = r.json()
        raw_ids = payload.get("objectIDs") or payload.get("objectIds") or payload.get("ids") or []
        ids = raw_ids[: min(8, limit * 2)]
        items = []
        for oid in ids:
            if len(items) >= limit:
                break
            try:
                ro = httpx.get(
                    f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}",
                    headers=UA,
                    timeout=8,
                )
                if ro.status_code != 200:
                    continue
                obj = ro.json()
                img = obj.get("primaryImageSmall") or obj.get("primaryImage")
                if not img:
                    continue
                items.append({
                    "source": "Met Museum (CC0)",
                    "title": str(obj.get("title") or f"Artwork #{oid}"),
                    "thumb_url": img,
                    "full_url": obj.get("primaryImage") or img,
                    "culture": str(obj.get("culture") or obj.get("period") or ""),
                    "date": str(obj.get("objectDate") or ""),
                    "license": "Public Domain (CC0)",
                    "description": f"{obj.get('medium', '')} {obj.get('objectDate', '')}".strip()[:140],
                })
            except Exception:
                continue
        return items
    except Exception:
        return []


def research_visual_direction(topic: str, niche: str, style_id: str, scenes: list[dict] | None = None) -> dict:
    """Use Gemini + Reference DNA + Wikimedia/Met Open Access to produce an actionable Art Direction Bible."""
    dna = load_reference_dna()
    aliases = dna.get("style_aliases") or {}
    mapped_id = aliases.get(style_id, style_id)
    fmt = next((x for x in dna.get("core_viral_formats", []) if x["id"] in (style_id, mapped_id)), None)
    micro = next((x for x in dna.get("ten_micro_animation_styles_from_71276", []) if x["id"] in (style_id, mapped_id)), None)
    style_ctx = json.dumps(fmt or micro or {"id": style_id}, ensure_ascii=False)
    scene_ctx = json.dumps(
        [{"id": i, "headline": s.get("headline", ""), "say": s.get("say", "")} for i, s in enumerate(scenes or [])],
        ensure_ascii=False,
    )

    prompt = f"""You are a Senior Art Director & Visual Researcher for viral 9:16 animated Reels.
Topic: {topic}
Niche: {niche}
Target Reference Style DNA: {style_ctx}
Scenes (if provided): {scene_ctx}

Create a cohesive Visual Bible & per-scene art direction plan.
Return ONLY valid JSON:
{{
  "art_style_summary": "2-sentence consistent visual direction",
  "palette": ["#hex1", "#hex2", "#hex3", "#hex4", "#hex5"],
  "lighting_mood": "e.g. volumetric warm temple candlelight with deep obsidian shadows",
  "character_bible": [{{"name": "Character/Subject", "visual_traits": "consistent clothing, colors, proportions, props"}}],
  "negative_prompt": "things to avoid (text watermarks, blurry limbs, extra fingers, cluttered background)",
  "archive_search_queries": ["2-3 concise English art/historical search queries for Wikimedia Commons & Met Museum"],
  "scene_prompts": [
    {{"scene_index": 0, "visual_prompt": "detailed 9:16 art prompt matching style & character bible, NO text inside image", "camera_move": "zoom_in|zoom_out|pan_left|pan_right|float", "mood": "tense|mystical|dramatic|warm|clean"}}
  ]
}}"""
    bible = llm.ask_json(prompt)
    if not isinstance(bible, dict):
        bible = {"art_style_summary": f"Cohesive {style_id} visual treatment for {topic}", "archive_search_queries": [topic]}

    queries = [str(q).strip() for q in (bible.get("archive_search_queries") or [topic]) if str(q).strip()][:2]
    refs: list[dict] = []
    seen: set[str] = set()
    for q in queries:
        for item in (_search_met_museum(q, limit=3) + _search_wikimedia(q, limit=4)):
            u = item.get("thumb_url") or ""
            if u and u not in seen:
                seen.add(u)
                refs.append(item)

    bible["references"] = refs[:10]
    return bible


def _generate_gemini_image(visual_prompt: str, out_path: Path, aspect: str = "9:16") -> Path:
    """Generate raster scene art using Gemini API (rotates across all configured comma-separated Gemini keys)."""
    from . import quota
    keys = [k for _, k, _ in quota.get_provider_keys("gemini")]
    if not keys:
        raise RuntimeError("GEMINI_API_KEY not configured")
    from google import genai
    from google.genai import types

    full_prompt = (
        f"{visual_prompt}. Vertical {aspect} composition, cinematic dramatic lighting, rich illustration detail, "
        "clean upper and lower safe zones, strictly NO text, NO letters, NO watermarks."
    )
    last_err = None
    for key in keys:
        client = genai.Client(api_key=key)
        # Try Imagen 3 / 4 first if enabled on key, then Gemini native image generation models
        for im_model in ("imagen-3.0-generate-002", "imagen-4.0-generate-001"):
            try:
                res = client.models.generate_images(
                    model=im_model,
                    prompt=full_prompt,
                    config=types.GenerateImagesConfig(number_of_images=1, aspect_ratio=aspect),
                )
                imgs = getattr(res, "generated_images", None) or []
                if imgs and getattr(imgs[0], "image", None) and getattr(imgs[0].image, "image_bytes", None):
                    out_path.parent.mkdir(parents=True, exist_ok=True)
                    out_path.write_bytes(imgs[0].image.image_bytes)
                    return out_path
            except Exception as e:
                last_err = e

        for gm_model in ("gemini-2.5-flash-image", "gemini-3.1-flash-image"):
            try:
                res = client.models.generate_content(
                    model=gm_model,
                    contents=full_prompt,
                    config=types.GenerateContentConfig(response_modalities=["IMAGE", "TEXT"]),
                )
                for cand in getattr(res, "candidates", None) or []:
                    for part in getattr(getattr(cand, "content", None), "parts", None) or []:
                        inline = getattr(part, "inline_data", None)
                        if inline and getattr(inline, "data", None):
                            raw = inline.data
                            if isinstance(raw, str):
                                raw = base64.b64decode(raw)
                            out_path.parent.mkdir(parents=True, exist_ok=True)
                            out_path.write_bytes(raw)
                            return out_path
            except Exception as e:
                last_err = e

    raise RuntimeError(f"Gemini image generation unavailable on current key/tier: {str(last_err)[:180]}")


def _generate_pollinations_image(visual_prompt: str, out_path: Path, aspect: str = "9:16", seed: int | None = None) -> Path:
    """Free zero-key Flux/SDXL image generation via Pollinations.ai."""
    w, h = (768, 1344) if aspect == "9:16" else (1280, 720)
    clean_p = f"{visual_prompt}, masterpiece illustration, cinematic lighting, no text, no watermark, no letters"
    q = urllib.parse.quote(clean_p[:550], safe="")
    sd = seed if seed is not None else (uuid.uuid4().int % 999999)
    url = f"https://image.pollinations.ai/prompt/{q}?width={w}&height={h}&seed={sd}&nologo=true&enhance=true"
    r = httpx.get(url, headers=UA, follow_redirects=True, timeout=65)
    ct = (r.headers.get("content-type") or "").lower()
    if r.status_code != 200 or not ct.startswith("image/") or len(r.content) < 4000:
        raise RuntimeError(f"Pollinations returned HTTP {r.status_code} ({ct})")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(r.content)
    return out_path


def _generate_omniroute_image(visual_prompt: str, out_path: Path, aspect: str = "9:16") -> Path:
    """Optional external OmniRoute (:20128) OpenAI-compatible /v1/images/generations fallback."""
    if not llm.omniroute_enabled():
        raise RuntimeError("OmniRoute disabled")
    base = llm.omniroute_url()
    key = (os.getenv("OMNIROUTE_API_KEY") or "omniroute-local").strip()
    size = "1024x1792" if aspect == "9:16" else "1792x1024"
    r = httpx.post(
        f"{base}/images/generations",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={"model": "auto", "prompt": f"{visual_prompt}, cinematic illustration, no text, no watermark", "size": size, "response_format": "b64_json"},
        timeout=45,
    )
    if r.status_code != 200:
        raise RuntimeError(f"OmniRoute images HTTP {r.status_code}")
    data = (r.json().get("data") or [{}])[0]
    if data.get("b64_json"):
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(base64.b64decode(data["b64_json"]))
        return out_path
    if data.get("url"):
        img = httpx.get(data["url"], follow_redirects=True, timeout=30)
        if img.status_code == 200 and len(img.content) > 2000:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(img.content)
            return out_path
    raise RuntimeError("OmniRoute returned no image bytes")


def generate_scene_asset(
    pid: str,
    scene_idx: int,
    visual_prompt: str,
    style_id: str = "folk_katha",
    engine: str = "auto",
    palette: list[str] | None = None,
    aspect: str = "9:16",
) -> dict:
    """Generate a scene visual asset with raster image providers; never synthesize illustrations with a text LLM."""
    safe_id(pid, "motion_project_id")
    art_dir = DATA / "motion" / pid / "art"
    art_dir.mkdir(parents=True, exist_ok=True)
    stamp = uuid.uuid4().hex[:6]
    # Remove any orphaned earlier assets for this scene slot
    for old_f in list(art_dir.glob(f"s{scene_idx}_*")) + list(art_dir.glob(f"ref_s{scene_idx}_*")):
        old_f.unlink(missing_ok=True)

    style_hint = style_id.replace("_", " ").strip()
    pal_hint = f", color palette: {', '.join(palette[:5])}" if palette else ""
    enriched_prompt = f"{visual_prompt}. Art style: {style_hint}{pal_hint}".strip()

    # Legacy SVG presets now resolve to actual image providers.
    if engine in ("auto", "gemini_image", "svg_art"):
        order = (["omniroute"] if llm.omniroute_enabled() else []) + ["gemini_image", "pollinations"]
    elif engine == "omniroute":
        order = ["omniroute"]
    elif engine == "pollinations":
        order = ["pollinations"]
    else:
        raise ValueError(f"Unknown image engine: {engine}")
    errors = []
    for eng in order:
        try:
            if eng == "omniroute":
                dst = art_dir / f"s{scene_idx}_{stamp}.png"
                _generate_omniroute_image(enriched_prompt, dst, aspect=aspect)
                return {"ok": True, "engine": "omniroute", "image_url": f"/media/motion/{pid}/art/{dst.name}"}
            if eng == "gemini_image":
                dst = art_dir / f"s{scene_idx}_{stamp}.png"
                _generate_gemini_image(enriched_prompt, dst, aspect=aspect)
                return {"ok": True, "engine": "gemini_image", "image_url": f"/media/motion/{pid}/art/{dst.name}"}
            if eng == "pollinations":
                dst = art_dir / f"s{scene_idx}_{stamp}.jpg"
                _generate_pollinations_image(enriched_prompt, dst, aspect=aspect)
                return {"ok": True, "engine": "pollinations", "image_url": f"/media/motion/{pid}/art/{dst.name}"}
        except Exception as e:
            errors.append(f"{eng}: {str(e)[:120]}")
    raise RuntimeError("All art engines failed: " + " | ".join(errors))


def download_reference_to_scene(pid: str, scene_idx: int, image_url: str) -> dict:
    """Download a researched Wikimedia/Met Museum open-access image locally and return its /media URL."""
    safe_id(pid, "motion_project_id")
    if not re.match(r"^https://", image_url or ""):
        raise ValueError("Reference URL must start with https://")
    art_dir = DATA / "motion" / pid / "art"
    art_dir.mkdir(parents=True, exist_ok=True)
    r = httpx.get(image_url, headers=UA, follow_redirects=True, timeout=25)
    ct = (r.headers.get("content-type") or "").lower()
    if r.status_code != 200 or not ct.startswith("image/") or "svg" in ct:
        raise RuntimeError(f"Could not download reference raster image (HTTP {r.status_code}, {ct})")
    if len(r.content) < 512 or len(r.content) > 15 * 1024 * 1024:
        raise RuntimeError("Reference image size out of allowed bounds (512B..15MB)")
    for old_f in list(art_dir.glob(f"s{scene_idx}_*")) + list(art_dir.glob(f"ref_s{scene_idx}_*")):
        old_f.unlink(missing_ok=True)
    ext = ".png" if "png" in ct else ".webp" if "webp" in ct else ".jpg"
    dst = art_dir / f"ref_s{scene_idx}_{uuid.uuid4().hex[:6]}{ext}"
    dst.write_bytes(r.content)
    return {"ok": True, "engine": "reference_media", "image_url": f"/media/motion/{pid}/art/{dst.name}"}


# ---- FastAPI Routes ----

class ResearchReq(BaseModel):
    topic: str
    niche: str = "General Storytelling"
    style_id: str = "folk_katha"
    scenes: list[dict] = []


@router.get("/dna")
def get_dna():
    return load_reference_dna()


@router.post("/research")
def api_research(b: ResearchReq):
    if not b.topic.strip():
        raise HTTPException(400, "Topic is required")
    try:
        return research_visual_direction(b.topic, b.niche, b.style_id, b.scenes)
    except Exception as e:
        raise HTTPException(500, f"Art research failed: {str(e)[:220]}") from e


@router.get("/search-archives")
def api_search_archives(q: str, limit: int = 8):
    q = (q or "").strip()
    if not q:
        return {"items": []}
    half = max(2, limit // 2)
    items = _search_met_museum(q, limit=half) + _search_wikimedia(q, limit=max(2, limit - half))
    return {"query": q, "items": items[:limit]}


class GenSceneReq(BaseModel):
    pid: str
    scene_idx: int
    visual_prompt: str
    style_id: str = "folk_katha"
    engine: str = "auto"
    palette: list[str] | None = None
    aspect: str = "9:16"
    camera_move: str = "zoom_in"


@router.post("/generate-scene")
def api_generate_scene(b: GenSceneReq):
    from . import motion as motion_mod

    pr = motion_mod.load(b.pid)
    scenes = (pr.get("script") or {}).get("scenes") or []
    if b.scene_idx < 0 or b.scene_idx >= len(scenes):
        raise HTTPException(400, "Scene index out of range")
    try:
        res = generate_scene_asset(
            b.pid, b.scene_idx, b.visual_prompt, style_id=b.style_id,
            engine=b.engine, palette=b.palette, aspect=b.aspect,
        )
    except Exception as e:
        raise HTTPException(502, str(e)) from e
    scenes[b.scene_idx]["image_url"] = res["image_url"]
    scenes[b.scene_idx]["visual_prompt"] = b.visual_prompt
    scenes[b.scene_idx]["art_engine"] = res["engine"]
    scenes[b.scene_idx]["camera_move"] = b.camera_move
    motion_mod.save(pr)
    return {**res, "project": pr}


class GenAllReq(BaseModel):
    style_id: str = "folk_katha"
    engine: str = "auto"
    palette: list[str] | None = None
    aspect: str = "9:16"
    overwrite: bool = False


@router.post("/generate-all/{pid}")
def api_generate_all(pid: str, b: GenAllReq):
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from . import motion as motion_mod

    pr = motion_mod.load(pid)
    scenes = (pr.get("script") or {}).get("scenes") or []
    if not scenes:
        raise HTTPException(400, "Project has no scenes")

    tasks = []
    for i, sc in enumerate(scenes):
        if sc.get("image_url") and not b.overwrite:
            continue
        vp = (sc.get("visual_prompt") or "").strip()
        if not vp:
            vp = f"{sc.get('headline', '')}. {sc.get('body', '')} {sc.get('say', '')}".strip()
        tasks.append((i, vp))

    generated = 0
    errors = []

    def _run(item):
        idx, vp = item
        return idx, vp, generate_scene_asset(
            pid, idx, vp, style_id=b.style_id, engine=b.engine, palette=b.palette, aspect=b.aspect
        )

    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(_run, t) for t in tasks]
        for fut in as_completed(futs):
            try:
                idx, vp, res = fut.result()
                scenes[idx]["image_url"] = res["image_url"]
                scenes[idx]["visual_prompt"] = vp
                scenes[idx]["art_engine"] = res["engine"]
                scenes[idx].setdefault("camera_move", "zoom_in" if idx % 2 == 0 else "pan_right")
                generated += 1
            except Exception as e:
                errors.append(str(e)[:120])

    motion_mod.save(pr)
    return {"ok": True, "generated": generated, "errors": errors, "project": pr}


class ApplyRefReq(BaseModel):
    image_url: str
    camera_move: str = "zoom_in"


@router.post("/apply-reference/{pid}/{scene_idx}")
def api_apply_reference(pid: str, scene_idx: int, b: ApplyRefReq):
    from . import motion as motion_mod

    pr = motion_mod.load(pid)
    scenes = (pr.get("script") or {}).get("scenes") or []
    if scene_idx < 0 or scene_idx >= len(scenes):
        raise HTTPException(400, "Scene index out of range")
    try:
        res = download_reference_to_scene(pid, scene_idx, b.image_url)
    except Exception as e:
        raise HTTPException(502, str(e)) from e
    scenes[scene_idx]["image_url"] = res["image_url"]
    scenes[scene_idx]["art_engine"] = "reference_media"
    scenes[scene_idx]["camera_move"] = b.camera_move
    motion_mod.save(pr)
    return {**res, "project": pr}
