"""Unified environment loader supporting .env, env.local, and .env.local across any PC."""
from __future__ import annotations
import os
from pathlib import Path
from dotenv import dotenv_values

ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_CANDIDATES = (
    ROOT_DIR / ".env",
    ROOT_DIR / "env.local",
    ROOT_DIR / ".env.local",
    ROOT_DIR / "frontend" / ".env.local",
)


def load_project_env(override: bool = False) -> list[str]:
    """Load env files in priority order (.env < env.local < .env.local).

    Non-empty values in higher-priority files always win over lower-priority files,
    while blank placeholders (e.g. `GEMINI_API_KEY=`) never erase already-set values.
    """
    loaded_files: list[str] = []
    merged: dict[str, str] = {}

    for path in ENV_CANDIDATES:
        if not path.exists() or not path.is_file():
            continue
        try:
            vals = dotenv_values(path, encoding="utf-8")
        except Exception:
            continue
        rel_name = str(path.relative_to(ROOT_DIR)) if path.parent != ROOT_DIR and path.is_relative_to(ROOT_DIR) else path.name
        loaded_files.append(rel_name)
        for k, v in vals.items():
            if not k or v is None:
                continue
            sv = str(v).strip()
            if sv or k not in merged:
                merged[k] = sv

    for k, sv in merged.items():
        if not sv:
            continue
        if override or not (os.environ.get(k) or "").strip():
            os.environ[k] = sv

    return loaded_files
