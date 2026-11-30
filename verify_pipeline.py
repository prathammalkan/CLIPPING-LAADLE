#!/usr/bin/env python3
"""Pipeline Environment & Dependency Verification Script
Run this script on any new device to confirm that all prerequisites are met.
"""

import sys
import shutil
import subprocess
from pathlib import Path

def test_check(name, success, details=""):
    badge = "[PASS]" if success else "[FAIL]"
    print(f"{badge} {name:<25} {details}")
    return success

def main():
    print("=" * 60)
    print(" TIMELY CREATION PIPELINE - PRE-FLIGHT ENVIRONMENT CHECK")
    print("=" * 60)

    all_passed = True

    # 1. Python Version
    py_ver = sys.version.split()[0]
    py_ok = sys.version_info >= (3, 10)
    all_passed &= test_check("Python 3.10+", py_ok, f"(Found: {py_ver})")

    # 2. FFmpeg binary in PATH
    ffmpeg_path = shutil.which("ffmpeg")
    all_passed &= test_check("FFmpeg Binary", bool(ffmpeg_path), f"({ffmpeg_path or 'Not in PATH'})")

    # 3. FFprobe binary in PATH
    ffprobe_path = shutil.which("ffprobe")
    all_passed &= test_check("FFprobe Binary", bool(ffprobe_path), f"({ffprobe_path or 'Not in PATH'})")

    # 4. Deno JS Runtime (recommended for yt-dlp YouTube EJS)
    deno_path = shutil.which("deno")
    test_check("Deno JS Runtime", bool(deno_path), f"({deno_path})" if deno_path else "(Optional: recommended for YouTube extraction)")

    # 5. yt-dlp package
    try:
        import yt_dlp
        yt_ok = True
        yt_ver = yt_dlp.version.__version__
    except ImportError:
        yt_ok = False
        yt_ver = "Not installed"
    all_passed &= test_check("yt-dlp Package", yt_ok, f"(Found: {yt_ver})")

    # 6. Local env_loader & roman transliteration module
    sys.path.insert(0, str(Path(__file__).parent / "pipeline"))
    try:
        import env_loader
        env_files = env_loader.load_project_env()
        env_detail = f"(Loaded: {', '.join(env_files)})" if env_files else "(No .env/.env.local found yet — using defaults)"
        test_check("Env Loader (.env.local)", True, env_detail)
    except Exception as e:
        all_passed &= test_check("Env Loader (.env.local)", False, f"({e})")

    try:
        import roman
        sample = roman.transliterate("नमस्ते भाई").strip()
        roman_ok = len(sample) > 0
        details = f"(Test: 'नमस्ते भाई' -> '{sample}')"
    except Exception as e:
        roman_ok = False
        details = f"({e})"
    all_passed &= test_check("roman.py Module", roman_ok, details)

    # 7. Hardware Acceleration (NVENC)
    nvenc_ok = False
    if ffmpeg_path:
        try:
            res = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True)
            nvenc_ok = "h264_nvenc" in res.stdout
        except Exception:
            pass
    test_check("NVIDIA NVENC (GPU)", nvenc_ok, "(Optional: CPU libx264 will be used as fallback)" if not nvenc_ok else "(Enabled: Fast hardware encoding)")

    print("=" * 60)
    if all_passed:
        print(">> ALL CORE PREREQUISITES VERIFIED! Pipeline is ready to run.")
    else:
        print(">> SOME REQUIREMENTS ARE MISSING! Please review the failures above.")
        print("   Run .\\setup.ps1 (Windows) or ./setup.sh (macOS/Linux) to install them.")
    print("=" * 60)
    if not all_passed:
        sys.exit(1)

if __name__ == "__main__":
    main()
