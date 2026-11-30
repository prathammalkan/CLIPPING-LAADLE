"""Zero-dependency environment loader for .env, env.local, and .env.local in project root."""
from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
ENV_CANDIDATES = (
    ROOT_DIR / ".env",
    ROOT_DIR / "env.local",
    ROOT_DIR / ".env.local",
)


def _parse_env_file(path: Path) -> dict[str, str]:
    try:
        from dotenv import dotenv_values  # type: ignore

        raw = dotenv_values(path, encoding="utf-8")
        return {k: str(v).strip() for k, v in raw.items() if k and v is not None}
    except Exception:
        pass

    parsed: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("export "):
            s = s[7:].strip()
        if "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
            v = v[1:-1]
        if k:
            parsed[k] = v
    return parsed


def load_project_env(override: bool = False) -> list[str]:
    """Load env files in priority order (.env < env.local < .env.local)."""
    loaded: list[str] = []
    merged: dict[str, str] = {}

    for path in ENV_CANDIDATES:
        if not path.exists() or not path.is_file():
            continue
        vals = _parse_env_file(path)
        loaded.append(path.name)
        for k, sv in vals.items():
            if sv or k not in merged:
                merged[k] = sv

    for k, sv in merged.items():
        if not sv:
            continue
        if override or not (os.environ.get(k) or "").strip():
            os.environ[k] = sv

    return loaded
