"""ClipForge YouTube Cookie Validator & Test Utility."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import env_loader, ffutils, neon_clipper  # noqa: E402

env_loader.load_project_env()

print("=== ClipForge YouTube Cookies Inspector ===")
cookie_path = neon_clipper.find_cookies_file()

if not cookie_path:
    print("[INFO] No cookies.txt found. Public YouTube videos work without cookies via Deno EJS.")
    print("If you need age-restricted/member videos, export cookies.txt to:")
    print(f"  {ROOT / 'cookies.txt'} or {ffutils.DATA / 'cookies.txt'}")
else:
    print(f"[FOUND] Cookies file: {cookie_path} ({cookie_path.stat().st_size} bytes)")

print("\nTesting yt-dlp + Deno EJS runtime...")
base_cmd = neon_clipper.ytdlp_base()
test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
cmd = base_cmd + ["--print", "%(title)s", "--", test_url]

try:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if r.returncode == 0:
        print(f"[SUCCESS] yt-dlp OK! Video title: {r.stdout.strip()}")
    else:
        print("[FAILED] yt-dlp output:")
        print((r.stderr or r.stdout)[:500])
except Exception as e:
    print(f"[ERROR] Test failed: {e}")
