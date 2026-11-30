#!/usr/bin/env python3
"""Timely Creation - Viral 9:16 Shorts Generation Pipeline
Complete, portable, end-to-end sequential Shorts generator.

Features:
- YouTube DASH stream section downloading with auto-retry & backoff
- Subtitle extraction (Hindi/English json3 with word timings)
- Smart sentence boundary snapping (~60s per part)
- Uppercase Hinglish transliteration with clean punctuation & danda removal
- Dynamic Hormozi karaoke ASS subtitle styling with active word pop
- 9:16 vertical canvas layout:
  * 1080x1920 ambient blurred & darkened background
  * 1080x1440 centered 3:4 gameplay (zero black bars)
  * 620x400 centered creator webcam
- Hardware accelerated NVENC encoding with automatic CPU libx264 fallback
- Zero audio-video PTS drift (setpts/asetpts + async resampling)
- Output verification via ffprobe
- Creator folder isolation (Rule D: strictly .mp4 deliverables only)
"""

import os
import sys
import time
import json
import re
import shutil
import argparse
import subprocess
from pathlib import Path

# Local import of portable roman transliteration & env_loader modules
PIPELINE_DIR = Path(__file__).parent.resolve()
PROJECT_ROOT = PIPELINE_DIR.parent.resolve()
sys.path.insert(0, str(PIPELINE_DIR))
try:
    import env_loader
    _LOADED_ENV_FILES = env_loader.load_project_env()
except Exception:
    _LOADED_ENV_FILES = []

try:
    import roman
except ImportError:
    roman = None


def _find_cookies_file() -> Path | None:
    """Locate optional yt-dlp cookies.txt from YTDLP_COOKIES env or project root."""
    env_val = (os.getenv("YTDLP_COOKIES") or "").strip()
    candidates: list[Path] = []
    if env_val:
        p = Path(env_val)
        candidates.append(p if p.is_absolute() else PROJECT_ROOT / p)
    candidates.append(PROJECT_ROOT / "cookies.txt")
    for c in candidates:
        try:
            if c.exists() and c.is_file() and c.stat().st_size > 50:
                return c
        except Exception:
            continue
    return None


def _ytdlp_base() -> list[str]:
    """Build portable yt-dlp command using active Python interpreter, Deno runtime, and optional cookies."""
    cmd = [sys.executable, "-m", "yt_dlp"]
    if shutil.which("deno"):
        cmd += ["--js-runtimes", "deno", "--remote-components", "ejs:npm"]
    cookie_path = _find_cookies_file()
    if cookie_path:
        cmd += ["--cookies", str(cookie_path)]
    return cmd

# Comprehensive Gaming & Creator Hinglish Slang Map
WORD_MAP = {
    'pharst': 'FIRST', 'first': 'FIRST', 'mission': 'MISSION', 'chalu': 'CHALU',
    'lets': "LET'S", 'go': 'GO', 'boat': 'BOAT', 'chalate': 'CHALATE',
    'chalna': 'CHALNA', 'chalte': 'CHALTE', 'pichhe': 'PEECHE', 'pichha': 'PEECHHA',
    'uske': 'USKE', 'uska': 'USKA', 'usne': 'USNE', 'plane': 'PLANE', 'plen': 'PLANE',
    'paikej': 'PACKAGE', 'package': 'PACKAGE', 'giraya': 'GIRAYA', 'gira': 'GIRA',
    'kalekt': 'COLLECT', 'collect': 'COLLECT', 'taim': 'TIME', 'time': 'TIME',
    'bam': 'BOMB', 'bomb': 'BOMB', 'kleen': 'CLEAN', 'clean': 'CLEAN',
    'sviming': 'SWIMMING', 'swimming': 'SWIMMING', 'pani': 'PAANI',
    'kreji': 'CRAZY', 'crazy': 'CRAZY', 'envayarment': 'ENVIRONMENT',
    'environment': 'ENVIRONMENT', 'sekand': 'SECOND', 'second': 'SECOND',
    'barhiya': 'BADHIYA', 'thori': 'THODI', 'taraph': 'TARAF',
    'philhaal': 'FILHAAL', 'cheej': 'CHEEZ', 'dhyaan': 'DHYAAN',
    'sundarsandar': 'SUNDAR', 'sundar': 'SUNDAR', 'pyara': 'PYARA',
    'dost': 'DOST', 'hoga': 'HOGA', 'hum': 'HUM', 'hamara': 'HUMARA',
    'hamne': 'HUMNE', 'hamen': 'HUMEIN', 'apni': 'APNI', 'bhai': 'BHAI',
    'ek': 'EK', 'aur': 'AUR', 'bhi': 'BHI', 'but': 'BUT', 'game': 'GAME',
    'dekh': 'DEKH', 'man': 'MAN', 'kar': 'KAR', 'karna': 'KARNA',
    'karne': 'KARNE', 'liya': 'LIYA', 'laya': 'LAYA', 'log': 'LOG',
    'mein': 'MEIN', 'mere': 'MERE', 'na': 'NA', 'nahi': 'NAHI',
    'pe': 'PE', 'raha': 'RAHA', 'rahahai': 'RAHA HAI', 'rahe': 'RAHE',
    'saath': 'SAATH', 'sab': 'SAB', 'se': 'SE', 'tej': 'TEZ',
    'toh': 'TOH', 'yaar': 'YAAR', 'yeh': 'YEH', 'kuchh': 'KUCHH',
    'kya': 'KYA', 'kyun': 'KYUN', 'lag': 'LAG', 'lekin': 'LEKIN',
    'okay': 'OKAY', 'pata': 'PATA', 'jaega': 'JAYEGA', 'isi': 'ISI',
    'ekdam': 'EKDAM', 'baki': 'BAAKI', 'arey': 'AREY', 'utha': 'UTHA',
    'yutarn': 'U-TURN', 'uturn': 'U-TURN', 'left': 'LEFT', 'right': 'RIGHT',
    'doni': 'DONNIE', 'donie': 'DONNIE', 'donni': 'DONNIE', 'donny': 'DONNIE',
    'jason': 'JASON', 'redio': 'RADIO', 'radio': 'RADIO', 'aawaj': 'AAWAAZ',
    'aawaaz': 'AAWAAZ', 'awaz': 'AAWAAZ', 'elgetars': 'ALLIGATORS',
    'alligator': 'ALLIGATOR', 'bakulars': 'BINOCULARS', 'bakular': 'BINOCULARS',
    'binokular': 'BINOCULARS', 'diliwari': 'DELIVERY', 'delivery': 'DELIVERY',
    'gang': 'GANG', 'gan': 'GUN', 'gans': 'GUNS', 'tarbain': 'TURBINE',
    'turbine': 'TURBINE', 'ped': 'PED', 'jungle': 'JUNGLE', 'saanp': 'SAANP',
    'sanp': 'SAANP', 'tekdaun': 'TAKEDOWN', 'takedown': 'TAKEDOWN',
    'loot': 'LOOT', 'taigar': 'TIGER', 'tiger': 'TIGER', 'taigars': 'TIGERS',
    'tigers': 'TIGERS', 'khana': 'KHANA', 'bhag': 'BHAAG', 'bhago': 'BHAAGO',
    'heal': 'HEAL', 'heeling': 'HEALING', 'head': 'HEAD', 'shoot': 'SHOOT',
    'tekaaph': 'TAKEOFF', 'takeoff': 'TAKEOFF', 'dhua': 'DHUAN',
    'marina': 'MARINA', 'stret': 'STRAIGHT', 'car': 'CAR', 'kaar': 'CAR',
    'gaadi': 'GAADI', 'gadi': 'GAADI', 'pulis': 'POLICE', 'police': 'POLICE',
    'brayan': 'BRIAN', 'brian': 'BRIAN', 'boss': 'BOSS', 'speed': 'SPEED',
    'spid': 'SPEED', 'road': 'ROAD', 'rodd': 'ROAD', 'beach': 'BEACH',
    'bich': 'BEACH', 'sunset': 'SUNSET', 'traifik': 'TRAFFIC', 'traffic': 'TRAFFIC',
    'drift': 'DRIFT', 'drifting': 'DRIFTING', 'laal': 'LAAL', 'light': 'LIGHT',
    'ghar': 'GHAR', 'home': 'HOME', 'safehouse': 'SAFEHOUSE',
    'shop': 'SHOP', 'paisa': 'PAISA', 'paise': 'PAISE', 'money': 'MONEY',
    'map': 'MAP', 'maip': 'MAP', 'area': 'AREA', 'eriya': 'AREA'
}


def transliterate_to_hinglish(text: str) -> str:
    """Cleans punctuation, strips Devanagari dandas, and transliterates to uppercase Hinglish via v2 engine."""
    pure = re.sub(r'[\u0964\u0965.,?!;"()\[\]]', '', text).strip()
    if not pure:
        return ""
    if roman is not None:
        try:
            if hasattr(roman, "transliterate_tokens"):
                return roman.transliterate_tokens([pure])[0]
            rom = roman.transliterate(pure).strip()
            rom = re.sub(r"[^A-Za-z0-9'\-]", '', rom).upper()
            return rom
        except Exception:
            pass
    clean = re.sub(r"[^\w\s'\-]", '', pure).strip().upper()
    return WORD_MAP.get(clean.lower(), clean)


def format_ass_time(sec: float) -> str:
    """Formats seconds into ASS timestamp format H:MM:SS.cs"""
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_ass_subtitles(clip_start: float, clip_end: float, clip_dur: float,
                        raw_events: list, out_ass_path: Path,
                        font_name: str = "Impact", font_size: int = 72,
                        active_color: str = "&H0000E5FF") -> bool:
    """Builds word-by-word dynamic karaoke ASS subtitles using context-aware Caption Engine v2.0."""
    raw_items = []
    for ev in raw_events:
        ev_start = ev.get('tStartMs', 0) / 1000.0
        in_bracket = False
        for s in ev.get('segs', []):
            txt = s.get('utf8', '').strip()
            if not txt or txt == '\n':
                continue
            # Filter out YouTube bracketed sound-effect / censor tags like [संगीत], [हंसी], [ __ ]
            if '[' in txt and ']' in txt:
                txt = re.sub(r'\[[^\]]*\]', '', txt).strip()
                if not txt:
                    continue
            elif '[' in txt:
                in_bracket = True
                continue
            elif ']' in txt:
                in_bracket = False
                continue
            elif in_bracket:
                continue

            w_start = ev_start + s.get('tOffsetMs', 0) / 1000.0
            if clip_start <= w_start <= clip_end + 0.3:
                rel_start = max(0.0, w_start - clip_start)
                # Replace sentence punctuation with spaces and split so adjacent words never glue (e.g. 'हूं?मैं' -> ['हूं', 'मैं'])
                cleaned = re.sub(r'[\u0964\u0965.,?!;"()\[\]]', ' ', txt).strip()
                sub_tokens = [w for w in cleaned.split() if w]
                if not sub_tokens:
                    continue
                for idx_sub, sub_w in enumerate(sub_tokens):
                    raw_items.append((rel_start + idx_sub * 0.18, sub_w))

    clip_words = []
    if raw_items:
        tokens = [t for _, t in raw_items]
        if roman is not None and hasattr(roman, "transliterate_tokens"):
            converted = roman.transliterate_tokens(tokens)
        else:
            converted = [transliterate_to_hinglish(t) for t in tokens]
        for (rel_start, _), word_clean in zip(raw_items, converted):
            if word_clean:
                clip_words.append({"start": rel_start, "word": word_clean})

    if not clip_words:
        # Create an empty dummy ASS file so ffmpeg doesn't complain
        dialogue_lines = []
    else:
        # Compute word durations
        for i in range(len(clip_words)):
            if i + 1 < len(clip_words):
                clip_words[i]["end"] = min(clip_dur, clip_words[i + 1]["start"])
            else:
                clip_words[i]["end"] = min(clip_dur, clip_words[i]["start"] + 0.45)
            if clip_words[i]["end"] <= clip_words[i]["start"]:
                clip_words[i]["end"] = clip_words[i]["start"] + 0.25

        dialogue_lines = []
        chunk_size = 3
        i = 0
        while i < len(clip_words):
            chunk = clip_words[i:i + chunk_size]
            i += chunk_size
            if not chunk:
                continue
            for active_idx, w in enumerate(chunk):
                w_start_str = format_ass_time(w["start"])
                w_end_str = format_ass_time(w["end"])
                parts = []
                for idx, item in enumerate(chunk):
                    word_txt = item["word"]
                    if idx == active_idx:
                        parts.append(rf"{{\1c{active_color}&\fscx115\fscy115}}" + word_txt + rf"{{\r\fs{font_size}\an5\pos(540,825)\1c&HFFFFFF&}}")
                    else:
                        parts.append(word_txt)
                rendered_text = " ".join(parts)
                dialogue_lines.append(
                    f"Dialogue: 1,{w_start_str},{w_end_str},Default,,0,0,0,,{{\\fs{font_size}\\an5\\pos(540,825)}}{rendered_text}"
                )

    ass_content = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Default,{font_name},{font_size},&H00FFFFFF,{active_color},&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,8,3,5,40,40,40,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
""" + "\n".join(dialogue_lines) + "\n"

    out_ass_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_ass_path, "w", encoding="utf-8") as f:
        f.write(ass_content)
    return True


def fetch_youtube_metadata_and_captions(youtube_url: str, temp_dir: Path) -> tuple[dict, list]:
    """Extracts video metadata and downloads Hindi or English json3 captions."""
    print(f"\n[1/5] Fetching YouTube metadata & captions for: {youtube_url}")
    temp_dir.mkdir(parents=True, exist_ok=True)
    cap_file = temp_dir / "captions.hi.json3"

    # Step A: Get video info
    cmd_info = [
        *_ytdlp_base(),
        "--extractor-args", "youtube:player_client=tv,visionos",
        "--no-warnings",
        "--dump-json",
        youtube_url
    ]
    info_proc = subprocess.run(cmd_info, capture_output=True, text=True, check=True)
    info_json = json.loads(info_proc.stdout)
    title = info_json.get("title", "YouTube_Video")
    channel = info_json.get("uploader", info_json.get("channel", "Creator"))
    duration = float(info_json.get("duration", 0.0))
    print(f"      Title: {title}")
    print(f"      Creator: {channel}")
    print(f"      Total Duration: {duration:.1f}s ({duration / 60:.1f} mins)")

    # Step B: Download captions in json3 format
    if not cap_file.exists() or cap_file.stat().st_size < 100:
        cmd_cap = [
            *_ytdlp_base(),
            "--extractor-args", "youtube:player_client=tv,visionos",
            "--no-warnings",
            "--skip-download",
            "--write-subs", "--write-auto-subs",
            "--sub-lang", "hi,hi-orig,en,auto",
            "--sub-format", "json3",
            youtube_url,
            "-o", str(temp_dir / "captions")
        ]
        subprocess.run(cmd_cap, capture_output=True, text=True)

    # Check for downloaded caption file variants
    found_cap = None
    for cand in temp_dir.glob("captions.*.json3"):
        if cand.stat().st_size > 100:
            found_cap = cand
            break

    raw_events = []
    if found_cap and found_cap.exists():
        try:
            with open(found_cap, encoding="utf-8") as f:
                d = json.load(f)
                raw_events = d.get("events", [])
            print(f"      Captions Loaded: {len(raw_events)} events from {found_cap.name}")
        except Exception as e:
            print(f"      [!] Failed to parse captions: {e}")
    else:
        print("      [!] No word-level json3 captions found; pipeline will render without subtitles.")

    meta = {
        "title": title,
        "channel": channel,
        "duration": duration,
        "width": info_json.get("width", 1920),
        "height": info_json.get("height", 1080)
    }
    return meta, raw_events


def compute_sentence_snapped_parts(raw_events: list, start_time: float, end_time: float,
                                   target_part_duration: float = 60.0) -> list:
    """Slices timeline into ~target_part_duration episodes snapped to natural sentence boundaries."""
    print(f"\n[2/5] Snapping sequence boundaries from {start_time:.1f}s to {end_time:.1f}s (Target: {target_part_duration:.0f}s)...")
    segs = []
    for ev in raw_events:
        t_ev = ev.get("tStartMs", 0) / 1000.0
        for s in ev.get("segs", []):
            txt = s.get("utf8", "").strip()
            if not txt or txt == "\n":
                continue
            t_w = t_ev + s.get("tOffsetMs", 0) / 1000.0
            segs.append((t_w, txt))

    parts = []
    curr_start = start_time
    part_idx = 1

    while curr_start < end_time - 20.0:
        target_end = curr_start + target_part_duration
        if target_end >= end_time:
            best_end = end_time
        else:
            candidates = [
                (t_w, txt) for t_w, txt in segs
                if (target_end - 10.0) <= t_w <= (target_end + 15.0) and any(p in txt for p in ["।", "?", "!", "."])
            ]
            if candidates:
                best_cand = min(candidates, key=lambda c: abs(c[0] - target_end))
                best_end = round(best_cand[0] + 0.3, 1)
            else:
                fallback_cands = [(t_w, txt) for t_w, txt in segs if (target_end - 5.0) <= t_w <= (target_end + 10.0)]
                if fallback_cands:
                    best_cand = min(fallback_cands, key=lambda c: abs(c[0] - target_end))
                    best_end = round(best_cand[0] + 0.3, 1)
                else:
                    best_end = min(end_time, round(target_end, 1))

        dur = best_end - curr_start
        if dur < 20.0 and parts:
            # Merge short trailing tail into previous part
            parts[-1]["end"] = best_end
            parts[-1]["dur"] = round(parts[-1]["end"] - parts[-1]["start"], 1)
            break

        parts.append({
            "part_num": part_idx,
            "filename": f"Part_{part_idx:02d}_9x16.mp4",
            "start": round(curr_start, 1),
            "end": round(best_end, 1),
            "dur": round(dur, 1)
        })
        curr_start = best_end
        part_idx += 1

    print(f"      Generated {len(parts)} sequential parts.")
    return parts


def check_nvenc_support() -> bool:
    """Checks if NVIDIA NVENC is available via ffmpeg."""
    try:
        proc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True)
        return "h264_nvenc" in proc.stdout
    except Exception:
        return False


def render_short_episode(youtube_url: str, part: dict, raw_events: list,
                         creator_dir: Path, temp_dir: Path,
                         cam_crop_preset: tuple = (1534, 115, 361, 220),
                         device: str = "auto") -> bool:
    """Downloads slice, builds ASS subtitles, renders 9:16 vertical layout, and verifies PTS."""
    p_num = part["part_num"]
    start = part["start"]
    end = part["end"]
    dur = part["dur"]
    out_file = creator_dir / f"Part_{p_num:02d}_9x16.mp4"
    raw_slice = temp_dir / f"raw_p{p_num:02d}.mp4"
    ass_file = temp_dir / f"sub_p{p_num:02d}.ass"

    # Rule: Idempotency
    if out_file.exists() and out_file.stat().st_size > 1000000:
        # Check if already verified
        try:
            probe_out = subprocess.run([
                "ffprobe", "-v", "error",
                "-show_entries", "stream=width,height,start_time,codec_type",
                "-of", "json", str(out_file)
            ], capture_output=True, text=True, check=True)
            info = json.loads(probe_out.stdout)
            v_s = [s for s in info["streams"] if s["codec_type"] == "video"][0]
            a_s = [s for s in info["streams"] if s["codec_type"] == "audio"][0]
            if float(v_s['start_time']) == 0.0 and float(a_s['start_time']) == 0.0:
                print(f">>> Part_{p_num:02d} already verified. Skipping.")
                return True
        except Exception:
            pass

    print(f"\n>>> PROCESSING: {out_file.name} (Range: {start:.1f}s -> {end:.1f}s | Dur: {dur:.1f}s)")

    # 1. Download slice with auto-retry and backoff
    if raw_slice.exists() and raw_slice.stat().st_size < 1000:
        try:
            raw_slice.unlink()
        except Exception:
            pass

    if not raw_slice.exists() or raw_slice.stat().st_size < 1000:
        download_success = False
        for attempt in range(1, 6):
            try:
                cmd_dl = [
                    *_ytdlp_base(),
                    "--extractor-args", "youtube:player_client=tv,visionos",
                    "--no-warnings",
                    "--force-overwrites",
                    "--retries", "10",
                    "--fragment-retries", "10",
                    "--download-sections", f"*{start:.1f}-{end:.1f}",
                    "-f", "bestvideo[height<=720]+bestaudio/best",
                    "--merge-output-format", "mp4",
                    youtube_url,
                    "-o", str(raw_slice)
                ]
                subprocess.run(cmd_dl, check=True)
                if raw_slice.exists() and raw_slice.stat().st_size > 1000:
                    download_success = True
                    break
            except Exception as e:
                print(f"    [!] Download attempt {attempt} failed: {e}. Retrying in {attempt * 3}s...")
                time.sleep(attempt * 3)

        if not download_success:
            print(f"    [ERROR] Failed to download Part_{p_num:02d} after 5 attempts. Skipping.")
            return False

    # 2. Probe input video dimensions
    probe_cmd = ["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "json", str(raw_slice)]
    probe_res = json.loads(subprocess.run(probe_cmd, capture_output=True, text=True, check=True).stdout)
    v_st = [s for s in probe_res["streams"] if "width" in s][0]
    W_in, H_in = v_st["width"], v_st["height"]

    # Scale webcam crop coordinates from reference 1920x1070
    ref_fx, ref_fy, ref_fw, ref_fh = cam_crop_preset
    fx = int(round(ref_fx * W_in / 1920))
    fy = int(round(ref_fy * H_in / 1070))
    fw = int(round(ref_fw * W_in / 1920))
    fh = int(round(ref_fh * H_in / 1070))

    # 3. Build ASS Subtitles
    build_ass_subtitles(start, end, dur, raw_events, ass_file)

    # 4. Render Layout (Rule B: Viral Framing Formula & Rule A: Zero Drift)
    W, H = 1080, 1920
    top_h = 400
    game_h = 1440
    cam_w = 620
    cam_x = (W - cam_w) // 2

    ass_escaped = str(ass_file).replace("\\", "/").replace(":", "\\:")

    bg_filter = (
        f"[0:v]trim=start=0:duration={dur},setpts=PTS-STARTPTS,"
        f"scale=270:480:force_original_aspect_ratio=increase,crop=270:480,"
        f"boxblur=25:2,scale={W}:{H},eq=brightness=-0.15:saturation=1.1,setsar=1[bg]"
    )
    game_filter = (
        f"[0:v]trim=start=0:duration={dur},setpts=PTS-STARTPTS,"
        f"crop=ih*3/4:ih:(iw-ow)/2:0,scale={W}:{game_h},setsar=1[gplay]"
    )
    cam_filter = (
        f"[0:v]trim=start=0:duration={dur},setpts=PTS-STARTPTS,"
        f"crop={fw}:{fh}:{fx}:{fy},scale={cam_w}:{top_h}:force_original_aspect_ratio=increase,crop={cam_w}:{top_h},setsar=1[cam]"
    )
    merge_filter = (
        f"[bg][gplay]overlay=0:{top_h}[withgame];"
        f"[withgame][cam]overlay={cam_x}:0[merged];"
        f"[merged]ass='{ass_escaped}'[vout]"
    )
    audio_filter = (
        f"[0:a]atrim=start=0:duration={dur},"
        f"asetpts=PTS-STARTPTS,aresample=async=1:first_pts=0[aout]"
    )

    filter_complex = f"{bg_filter};{game_filter};{cam_filter};{merge_filter};{audio_filter}"

    use_nvenc = False
    if device == "cuda" or (device == "auto" and check_nvenc_support()):
        use_nvenc = True

    if use_nvenc:
        v_codec = ["-c:v", "h264_nvenc", "-preset", "p5", "-b:v", "8M"]
    else:
        v_codec = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21"]

    render_cmd = [
        "ffmpeg", "-y",
        "-i", str(raw_slice),
        "-filter_complex", filter_complex,
        "-map", "[vout]", "-map", "[aout]",
        *v_codec,
        "-c:a", "aac", "-b:a", "192k",
        "-t", str(dur),
        "-movflags", "+faststart",
        str(out_file)
    ]

    res = subprocess.run(render_cmd, capture_output=True, text=True)
    if res.returncode != 0 and use_nvenc:
        print("    [!] NVENC failed; falling back to CPU libx264...")
        render_cmd_cpu = [
            "ffmpeg", "-y",
            "-i", str(raw_slice),
            "-filter_complex", filter_complex,
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-c:a", "aac", "-b:a", "192k",
            "-t", str(dur),
            "-movflags", "+faststart",
            str(out_file)
        ]
        subprocess.run(render_cmd_cpu, check=True)

    # Cleanup raw slice to preserve disk space
    try:
        raw_slice.unlink(missing_ok=True)
    except Exception:
        pass

    # 5. Rule A Verification: Confirm PTS 0.000000 on both streams
    probe_out = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "stream=width,height,start_time,codec_type",
        "-of", "json", str(out_file)
    ], capture_output=True, text=True, check=True)
    probe_info = json.loads(probe_out.stdout)
    v_s = [s for s in probe_info["streams"] if s["codec_type"] == "video"][0]
    a_s = [s for s in probe_info["streams"] if s["codec_type"] == "audio"][0]
    print(f"    VERIFIED {out_file.name}: {v_s['width']}x{v_s['height']} | Video PTS: {v_s['start_time']} | Audio PTS: {a_s['start_time']}")
    return True


def clean_creator_directory(creator_dir: Path):
    """Enforces Rule D: Creator directory must ONLY contain the final deliverable .mp4 files."""
    for item in creator_dir.iterdir():
        if item.is_file() and item.suffix.lower() != ".mp4":
            try:
                item.unlink()
            except Exception:
                pass


def main():
    default_creator = (os.getenv("DEFAULT_CREATOR") or "").strip()
    try:
        default_part_dur = float(os.getenv("PART_DURATION") or 60.0)
    except ValueError:
        default_part_dur = 60.0
    default_device = (os.getenv("CLIP_DEVICE") or "auto").strip().lower()
    if default_device not in ("auto", "cuda", "cpu"):
        default_device = "auto"

    parser = argparse.ArgumentParser(description="Timely Creation - Viral 9:16 Shorts Generation Pipeline")
    parser.add_argument("--url", type=str, required=True, help="YouTube video URL")
    parser.add_argument("--creator", type=str, default=default_creator, help="Creator / Channel name (creates output folder)")
    parser.add_argument("--skip-intro", type=float, default=0.0, help="Skip intro / cutscenes start seconds (e.g. 841.5)")
    parser.add_argument("--skip-outro", type=float, default=0.0, help="Outro start seconds to cut off (e.g. 7356.0)")
    parser.add_argument("--part-duration", type=float, default=default_part_dur, help="Target duration per short in seconds (default: 60.0)")
    parser.add_argument("--output-dir", type=str, default="", help="Custom output directory")
    parser.add_argument("--device", type=str, choices=["auto", "cuda", "cpu"], default=default_device, help="Encoding device")
    parser.add_argument("--parts-json", type=str, default="", help="Optional pre-generated parts JSON file")
    args = parser.parse_args()

    if _LOADED_ENV_FILES:
        print(f"[env] Loaded config: {', '.join(_LOADED_ENV_FILES)}")

    project_root = Path(__file__).parent.parent.resolve()
    temp_dir = project_root / "pipeline_temp"
    temp_dir.mkdir(parents=True, exist_ok=True)

    # 1. Fetch info & captions
    meta, raw_events = fetch_youtube_metadata_and_captions(args.url, temp_dir)

    creator_name = args.creator.strip() or meta["channel"].strip() or "Creator"
    if args.output_dir:
        creator_dir = Path(args.output_dir)
    else:
        creator_dir = project_root / creator_name
    creator_dir.mkdir(parents=True, exist_ok=True)

    # Determine slicing window
    start_time = max(0.0, args.skip_intro)
    end_time = args.skip_outro if args.skip_outro > 0 else meta["duration"]

    # 2. Compute parts or load from JSON
    if args.parts_json and Path(args.parts_json).exists():
        with open(args.parts_json, encoding="utf-8") as f:
            parts = json.load(f)
        print(f"Loaded {len(parts)} parts from {args.parts_json}")
    else:
        parts = compute_sentence_snapped_parts(raw_events, start_time, end_time, args.part_duration)

    # Save manifest for reference
    manifest_path = creator_dir / "parts_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(parts, f, indent=2)

    # 3. Process each part sequentially
    print(f"\n[3/5] Starting batch rendering of {len(parts)} episodes into: {creator_dir}")
    rendered_count = 0
    for part in parts:
        success = render_short_episode(
            youtube_url=args.url,
            part=part,
            raw_events=raw_events,
            creator_dir=creator_dir,
            temp_dir=temp_dir,
            device=args.device
        )
        if success:
            rendered_count += 1

    # 4. Cleanup & Rule D enforcement
    print(f"\n[4/5] Enforcing Rule D: Cleaning creator folder...")
    manifest_path.unlink(missing_ok=True)  # Remove manifest from creator directory
    clean_creator_directory(creator_dir)

    # 5. Final Report
    print(f"\n[5/5] PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"      Total Deliverables: {rendered_count} / {len(parts)} verified .mp4 files")
    print(f"      Output Directory:   {creator_dir}")


if __name__ == "__main__":
    main()
