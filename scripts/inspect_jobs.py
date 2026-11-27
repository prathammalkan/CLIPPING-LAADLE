"""Inspect ClipForge NeonClipper and Motion jobs from the local backend."""
import json
import os
import httpx

BASE = os.getenv("CLIPFORGE_API_URL", "http://127.0.0.1:8000").rstrip("/")

try:
    neon_jobs = httpx.get(f"{BASE}/api/neon/jobs", timeout=10).json()
    print(f"NeonClipper jobs: {len(neon_jobs)}")
    for j in neon_jobs:
        print(f"  - {j.get('id')} | {j.get('status')} | {j.get('progress')}% | {j.get('title') or j.get('url')}")

    motion_projects = httpx.get(f"{BASE}/api/motion/projects", timeout=10).json()
    print(f"Motion projects: {len(motion_projects)}")
    for p in motion_projects:
        print(f"  - {p.get('id')} | {p.get('status')} | {p.get('duration')}s | {p.get('brief')}")
except Exception as e:
    print(f"Error inspecting ClipForge backend at {BASE}: {e}")
    print(json.dumps({"hint": "Start ClipForge first via start.ps1 / start.sh"}, indent=2))
