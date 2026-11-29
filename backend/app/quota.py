"""Thread-safe persistent $0-Bill Multi-Key Rate Limiter & Sequential Auto-Swapper for Gemini, Gemma, and Groq.

Features:
- Multi-key pool per provider (GEMINI_API_KEY + GEMINI_API_KEYS, GROQ_API_KEY + GROQ_API_KEYS)
- Independent per-(key_id, model_id) RPM, TPM, RPD, Groq Audio-Sec/Hr, Audio-Sec/Day & cooldown tracking
- Sequential failover (Key #1 up to 85% -> Key #2 -> Key #3 -> 85-95% buffer -> strict 95% hard-stop)
- QuotaPausedError with exact reset countdown so jobs pause cleanly with local checkpoint cache
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from .ffutils import DATA, ROOT_DIR

LIMITS_FILE = ROOT_DIR / "model_rate_limits.json"
USAGE_FILE = DATA / "quota_usage.json"

_LOCK = threading.RLock()
_STATE: dict | None = None
_CONFIG: dict | None = None

_FALLBACK_POOLS = {
    "flagship": [
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.6-flash",
        "gemini-3.8-flash",
        "gemini-3.7-flash",
        "gemini-4-hydrogen",
    ],
    "bulk": [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemma-4-31b-it",
    ],
    "light": [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash-lite",
        "gemma-4-31b-it",
        "gemma-4-26b-a4b-it",
    ],
    "groq_llm": [
        "qwen/qwen3.8-27b",
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
    ],
    "groq_stt": [
        "whisper-large-v3-turbo",
        "whisper-large-v3",
    ],
}


class QuotaPausedError(RuntimeError):
    """Raised when ALL configured free-tier keys/models hit the 95% $0-bill hard-stop or cooldown.
    Signals the job worker to PAUSE (preserving local checkpoints) instead of failing!"""

    def __init__(self, message: str, reset_in_sec: int = 60, provider: str = "all", reason: str = "95% free-tier cap"):
        super().__init__(message)
        self.reset_in_sec = max(5, int(reset_in_sec))
        self.provider = provider
        self.reason = reason


def _utc_day() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _sec_until_utc_midnight() -> int:
    now = datetime.now(timezone.utc)
    nxt = (now + timedelta(days=1)).replace(hour=0, minute=0, second=5, microsecond=0)
    return max(30, int((nxt - now).total_seconds()))


def _num(v, default: int = 0) -> int:
    if v is None or isinstance(v, bool):
        return default
    if isinstance(v, (int, float)):
        return int(v)
    if str(v).lower() == "unlimited":
        return 10_000_000
    try:
        return int(float(v))
    except Exception:
        return default


def _split_keys(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [x.strip() for x in re.split(r"[\s,;]+", str(raw)) if x.strip()]


def _key_hash(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:6]


def get_provider_keys(provider: str) -> list[tuple[str, str, str]]:
    """Return deduplicated [(key_id, raw_key, display_label), ...] for 'gemini' or 'groq'.
    Never exposes raw keys in key_id or display_label."""
    p = provider.lower().strip()
    raw_list: list[str] = []
    if p == "gemini":
        raw_list += _split_keys(os.getenv("GEMINI_API_KEY"))
        raw_list += _split_keys(os.getenv("GEMINI_API_KEYS"))
    elif p == "groq":
        raw_list += _split_keys(os.getenv("GROQ_API_KEY"))
        raw_list += _split_keys(os.getenv("GROQ_API_KEYS"))
        # Include STT_API_KEY only if STT_BASE_URL points to Groq
        stt_base = (os.getenv("STT_BASE_URL") or "https://api.groq.com/openai/v1").lower()
        if "groq.com" in stt_base:
            raw_list += _split_keys(os.getenv("STT_API_KEY"))

    seen: set[str] = set()
    out: list[tuple[str, str, str]] = []
    for k in raw_list:
        if k in seen:
            continue
        seen.add(k)
        idx = len(out) + 1
        kid = f"k{idx}_{_key_hash(k)}"
        out.append((kid, k, f"Key #{idx}"))
    return out


def zero_bill_strict() -> bool:
    return (os.getenv("ZERO_BILL_MODE", "1") or "1").strip() != "0"


def auto_purge_enabled() -> bool:
    return (os.getenv("AUTO_PURGE_CACHE", "1") or "1").strip() != "0"


def _load_config() -> dict:
    global _CONFIG
    with _LOCK:
        if _CONFIG is not None:
            return _CONFIG
        cfg = {
            "soft_swap_ratio": 0.85,
            "hard_stop_ratio": 0.95,
            "limits": {},
            "pools": dict(_FALLBACK_POOLS),
        }
        if LIMITS_FILE.exists():
            try:
                raw = json.loads(LIMITS_FILE.read_text(encoding="utf-8"))
                pol = raw.get("policy") or {}
                cfg["soft_swap_ratio"] = float(pol.get("soft_swap_ratio", 0.85))
                cfg["hard_stop_ratio"] = float(pol.get("hard_stop_ratio", 0.95))

                pools = raw.get("recommended_swap_pools") or {}
                if pools.get("flagship_viral_and_vision"):
                    cfg["pools"]["flagship"] = list(pools["flagship_viral_and_vision"])
                if pools.get("high_rpd_bulk_fast"):
                    cfg["pools"]["bulk"] = list(pools["high_rpd_bulk_fast"])
                if pools.get("ultra_high_rpd_light_text"):
                    cfg["pools"]["light"] = list(pools["ultra_high_rpd_light_text"])
                if pools.get("groq_llm_overflow"):
                    cfg["pools"]["groq_llm"] = list(pools["groq_llm_overflow"])

                for m in raw.get("gemini_models") or []:
                    aid = m.get("api_id")
                    if not aid:
                        continue
                    cfg["limits"][aid] = {
                        "provider": "gemini",
                        "name": m.get("name", aid),
                        "rpm": _num(m.get("rpm_limit"), 0),
                        "tpm": _num(m.get("tpm_limit"), 0),
                        "rpd": _num(m.get("rpd_limit"), 0),
                        "ash": 0,
                        "asd": 0,
                        "usable": bool(m.get("usable", False)),
                    }
                for m in raw.get("groq_models") or []:
                    aid = m.get("api_id")
                    if not aid:
                        continue
                    cfg["limits"][aid] = {
                        "provider": "groq",
                        "name": aid,
                        "category": m.get("category", "LLM"),
                        "rpm": _num(m.get("rpm_limit"), 20),
                        "tpm": _num(m.get("tpm_limit"), 0),
                        "rpd": _num(m.get("rpd_limit"), 1000),
                        "ash": _num(m.get("audio_sec_per_hour_limit"), 0),
                        "asd": _num(m.get("audio_sec_per_day_limit"), 0),
                        "usable": bool(m.get("usable", True)),
                    }
            except Exception:
                pass
        _CONFIG = cfg
        return cfg


def _load_state() -> dict:
    global _STATE
    with _LOCK:
        today = _utc_day()
        if _STATE is not None and _STATE.get("day") == today:
            return _STATE
        st = {"day": today, "models": {}}
        if USAGE_FILE.exists():
            try:
                loaded = json.loads(USAGE_FILE.read_text(encoding="utf-8"))
                if loaded.get("day") == today and isinstance(loaded.get("models"), dict):
                    st = loaded
            except Exception:
                pass
        _STATE = st
        return st


def _save_state() -> None:
    with _LOCK:
        if _STATE is None:
            return
        USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = USAGE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(_STATE, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, USAGE_FILE)


def _slot_key(model_id: str, key_id: str | None = None) -> str:
    return f"{key_id}::{model_id}" if key_id else model_id


def _entry(model_id: str, key_id: str | None = None) -> dict:
    st = _load_state()
    sk = _slot_key(model_id, key_id)
    m = st["models"].setdefault(sk, {
        "rpd": 0,
        "asd": 0.0,
        "req_ts": [],     # [ts, ...] last 60s
        "tok_ev": [],     # [[ts, tokens], ...] last 60s
        "aud_ev": [],     # [[ts, audio_sec], ...] last 3600s
        "cooldown_until": 0.0,
        "cooldown_reason": "",
    })
    now = time.time()
    m["req_ts"] = [t for t in m.get("req_ts", []) if now - t < 60.0]
    m["tok_ev"] = [e for e in m.get("tok_ev", []) if now - e[0] < 60.0]
    m["aud_ev"] = [e for e in m.get("aud_ev", []) if now - e[0] < 3600.0]
    if m.get("cooldown_until", 0) <= now:
        m["cooldown_until"] = 0.0
        m["cooldown_reason"] = ""
    return m


def _check_fit(
    model_id: str,
    est_tokens: int = 0,
    audio_sec: float = 0.0,
    ratio: float = 0.85,
    key_id: str | None = None,
) -> tuple[bool, str]:
    """Return (allowed, reason) against RPM, TPM, RPD, ASH (audio/hr), ASD (audio/day) & cooldown."""
    cfg = _load_config()
    lim = cfg["limits"].get(model_id)
    if lim is not None and not lim.get("usable", True):
        return False, "zero-quota/disabled"

    m = _entry(model_id, key_id)
    now = time.time()
    if m["cooldown_until"] > now:
        rem = int(m["cooldown_until"] - now)
        return False, f"cooldown {rem}s ({m['cooldown_reason']})"

    if not lim or not zero_bill_strict():
        return True, "ok"

    rpm_lim = lim.get("rpm", 0)
    tpm_lim = lim.get("tpm", 0)
    rpd_lim = lim.get("rpd", 0)
    ash_lim = lim.get("ash", 0)
    asd_lim = lim.get("asd", 0)

    if rpm_lim > 0:
        cap = max(1, int(rpm_lim * ratio)) if ratio < 0.90 else max(1, round(rpm_lim * ratio))
        if (len(m["req_ts"]) + 1) > cap:
            return False, f"RPM {len(m['req_ts'])}/{rpm_lim}"
    if rpd_lim > 0 and (m["rpd"] + 1) > max(1, int(rpd_lim * ratio)):
        return False, f"RPD {m['rpd']}/{rpd_lim}"
    if tpm_lim > 0 and est_tokens > 0:
        cur_tpm = sum(e[1] for e in m["tok_ev"])
        if (cur_tpm + est_tokens) > int(tpm_lim * ratio):
            return False, f"TPM {cur_tpm + est_tokens}/{tpm_lim}"
    if ash_lim > 0 and audio_sec > 0:
        cur_ash = sum(e[1] for e in m["aud_ev"])
        if (cur_ash + audio_sec) > (ash_lim * ratio):
            return False, f"Audio/hr {int(cur_ash + audio_sec)}s/{ash_lim}s"
    if asd_lim > 0 and audio_sec > 0:
        if (m["asd"] + audio_sec) > (asd_lim * ratio):
            return False, f"Audio/day {int(m['asd'] + audio_sec)}s/{asd_lim}s"
    return True, "ok"


def get_pool(pool_name: str, preferred_first: str | None = None) -> list[str]:
    cfg = _load_config()
    base = list(cfg["pools"].get(pool_name) or _FALLBACK_POOLS.get(pool_name, []))
    if preferred_first and preferred_first.strip():
        pf = preferred_first.strip()
        lim = cfg["limits"].get(pf)
        if lim is None or lim.get("usable", True):
            base = [pf] + [x for x in base if x != pf]
    return base


def _ordered_models(pool_names: list[str], preferred_first: str | None = None) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for i, pname in enumerate(pool_names):
        for mid in get_pool(pname, preferred_first=preferred_first if i == 0 else None):
            if mid not in seen:
                seen.add(mid)
                ordered.append(mid)
    return ordered


def pick_models_for_call(
    pool_names: list[str],
    est_tokens: int = 1200,
    audio_sec: float = 0.0,
    preferred_first: str | None = None,
    key_id: str | None = None,
) -> list[str]:
    """Single-key / legacy helper returning ordered eligible models (<85% soft-swap first, then <95% hard-cap)."""
    cfg = _load_config()
    soft = cfg["soft_swap_ratio"]
    hard = cfg["hard_stop_ratio"]
    ordered = _ordered_models(pool_names, preferred_first=preferred_first)

    with _LOCK:
        soft_ok, hard_ok = [], []
        for mid in ordered:
            ok_s, _ = _check_fit(mid, est_tokens=est_tokens, audio_sec=audio_sec, ratio=soft, key_id=key_id)
            if ok_s:
                soft_ok.append(mid)
            else:
                ok_h, _ = _check_fit(mid, est_tokens=est_tokens, audio_sec=audio_sec, ratio=hard, key_id=key_id)
                if ok_h:
                    hard_ok.append(mid)
        return soft_ok + hard_ok


def record_provider_headers(provider: str, key_id: str | None, model_id: str, headers: dict) -> None:
    """Record real-time provider rate-limit telemetry directly from HTTP response headers."""
    if not headers or not key_id:
        return
    with _LOCK:
        m = _entry(model_id, key_id)
        rem_req = headers.get("x-ratelimit-remaining-requests") or headers.get("ratelimit-remaining")
        lim_req = headers.get("x-ratelimit-limit-requests") or headers.get("ratelimit-limit")
        rem_tok = headers.get("x-ratelimit-remaining-tokens")
        lim_tok = headers.get("x-ratelimit-limit-tokens")
        reset_req = headers.get("x-ratelimit-reset-requests")
        if rem_req is not None:
            try:
                m["provider_remaining_req"] = int(rem_req)
            except Exception:
                pass
        if lim_req is not None:
            try:
                m["provider_limit_req"] = int(lim_req)
            except Exception:
                pass
        if rem_tok is not None:
            try:
                m["provider_remaining_tok"] = int(rem_tok)
            except Exception:
                pass
        if reset_req is not None:
            try:
                m["provider_reset_sec"] = float(str(reset_req).rstrip("s"))
            except Exception:
                pass
        m["last_header_ts"] = time.time()
        _save_state()


def pick_key_model_pairs(
    provider: str,
    pool_names: list[str],
    est_tokens: int = 1200,
    audio_sec: float = 0.0,
    preferred_first: str | None = None,
) -> list[tuple[str, str, str, str]]:
    """Smart load-balanced multi-key failover across 3 keys:
    Ranks keys dynamically by least load (active RPM, RPD, cooldown status) so requests
    are smoothly balanced across Key #1, #2, #3 instead of exhausting one key.
    Returns [(key_id, raw_key, key_label, model_id), ...]."""
    keys = get_provider_keys(provider)
    if not keys:
        return []
    cfg = _load_config()
    soft = cfg["soft_swap_ratio"]
    hard = cfg["hard_stop_ratio"]
    ordered = _ordered_models(pool_names, preferred_first=preferred_first)

    with _LOCK:
        now = time.time()
        st = _load_state()

        # Dynamic load ranking: uncooled keys first, least active RPM in last 60s, least daily RPD
        def _key_load(k_tuple):
            kid = k_tuple[0]
            active_rpm = 0
            total_rpd = 0
            auth_bad = 0
            for sk, data in st.get("models", {}).items():
                if sk.startswith(f"{kid}::"):
                    active_rpm += len([t for t in data.get("req_ts", []) if now - t < 60.0])
                    total_rpd += int(data.get("rpd", 0))
                    if data.get("cooldown_until", 0) > now and "invalid" in str(data.get("cooldown_reason", "")).lower():
                        auth_bad = 1
            return (auth_bad, active_rpm, total_rpd)

        sorted_keys = sorted(keys, key=_key_load)

        soft_pairs: list[tuple[str, str, str, str]] = []
        hard_pairs: list[tuple[str, str, str, str]] = []
        for kid, raw_key, label in sorted_keys:
            for mid in ordered:
                ok_s, _ = _check_fit(mid, est_tokens=est_tokens, audio_sec=audio_sec, ratio=soft, key_id=kid)
                if ok_s:
                    soft_pairs.append((kid, raw_key, label, mid))
                else:
                    ok_h, _ = _check_fit(mid, est_tokens=est_tokens, audio_sec=audio_sec, ratio=hard, key_id=kid)
                    if ok_h:
                        hard_pairs.append((kid, raw_key, label, mid))
        return soft_pairs + hard_pairs


def total_available_audio_sec(
    provider: str = "groq",
    pool_name: str = "groq_stt",
    ratio: float | None = None,
) -> float:
    """Calculate total aggregate audio seconds currently available across ALL configured keys for a provider."""
    keys = get_provider_keys(provider)
    if not keys:
        return 0.0
    cfg = _load_config()
    if ratio is None:
        ratio = cfg.get("hard_stop_ratio", 0.95)
    models = get_pool(pool_name)
    if not models:
        return 0.0

    total_avail = 0.0
    with _LOCK:
        now = time.time()
        for kid, _, _ in keys:
            key_avail = 0.0
            for mid in models:
                lim = cfg["limits"].get(mid, {})
                if not lim or not lim.get("usable", True):
                    continue
                m = _entry(mid, kid)
                if m.get("cooldown_until", 0) > now:
                    continue
                ash_lim = lim.get("ash", 0)
                asd_lim = lim.get("asd", 0)
                cur_ash = sum(e[1] for e in m.get("aud_ev", []))
                rem_ash = max(0.0, (ash_lim * ratio) - cur_ash) if ash_lim > 0 else 999999.0
                rem_asd = max(0.0, (asd_lim * ratio) - float(m.get("asd", 0.0))) if asd_lim > 0 else 999999.0
                model_avail = min(rem_ash, rem_asd)
                if model_avail > key_avail:
                    key_avail = model_avail
            total_avail += key_avail
    return total_avail


def next_reset_seconds(provider: str, pool_names: list[str]) -> int:
    """Estimate shortest wait (in seconds) until ANY (key, model) in provider/pools frees up."""
    keys = get_provider_keys(provider)
    if not keys:
        return 60
    cfg = _load_config()
    hard = cfg["hard_stop_ratio"]
    ordered = _ordered_models(pool_names)
    now = time.time()
    waits: list[int] = []
    with _LOCK:
        for kid, _, _ in keys:
            for mid in ordered:
                lim = cfg["limits"].get(mid, {})
                if lim and not lim.get("usable", True):
                    continue
                m = _entry(mid, kid)
                if m["cooldown_until"] > now:
                    waits.append(max(5, int(m["cooldown_until"] - now)))
                    continue
                rpd_lim = lim.get("rpd", 0)
                if rpd_lim > 0 and (m["rpd"] + 1) > max(1, int(rpd_lim * hard)):
                    waits.append(_sec_until_utc_midnight())
                    continue
                asd_lim = lim.get("asd", 0)
                if asd_lim > 0 and float(m.get("asd", 0.0)) >= asd_lim * hard:
                    waits.append(_sec_until_utc_midnight())
                    continue
                ash_lim = lim.get("ash", 0)
                if ash_lim > 0 and sum(e[1] for e in m.get("aud_ev", [])) >= ash_lim * hard and m.get("aud_ev"):
                    oldest = min(e[0] for e in m["aud_ev"])
                    waits.append(max(15, int(3605 - (now - oldest))))
                    continue
                if m["req_ts"]:
                    oldest = min(m["req_ts"])
                    waits.append(max(5, int(62 - (now - oldest))))
                elif m["aud_ev"]:
                    oldest = min(e[0] for e in m["aud_ev"])
                    waits.append(max(15, int(3605 - (now - oldest))))
    return min(waits) if waits else 65


def record_llm(model_id: str, est_tokens: int, key_id: str | None = None) -> None:
    with _LOCK:
        m = _entry(model_id, key_id)
        now = time.time()
        m["rpd"] = int(m.get("rpd", 0)) + 1
        m["req_ts"].append(now)
        if est_tokens > 0:
            m["tok_ev"].append([now, int(est_tokens)])
        _save_state()


def record_stt(model_id: str, audio_sec: float, key_id: str | None = None) -> None:
    with _LOCK:
        m = _entry(model_id, key_id)
        now = time.time()
        m["rpd"] = int(m.get("rpd", 0)) + 1
        m["asd"] = round(float(m.get("asd", 0.0)) + float(audio_sec), 1)
        m["req_ts"].append(now)
        m["aud_ev"].append([now, round(float(audio_sec), 1)])
        _save_state()


def mark_cooldown(model_id: str, seconds: float, reason: str = "rate-limit", key_id: str | None = None) -> None:
    with _LOCK:
        m = _entry(model_id, key_id)
        m["cooldown_until"] = max(float(m.get("cooldown_until", 0.0)), time.time() + float(seconds))
        m["cooldown_reason"] = str(reason)[:80]
        _save_state()


def reset_counters() -> dict:
    global _STATE
    with _LOCK:
        _STATE = {"day": _utc_day(), "models": {}}
        _save_state()
    return snapshot()


def snapshot() -> dict:
    """Return full live multi-key free-tier quota telemetry + near-limit warnings for the Settings UI."""
    cfg = _load_config()
    g_keys = get_provider_keys("gemini")
    q_keys = get_provider_keys("groq")

    with _LOCK:
        st = _load_state()
        now = time.time()
        tracked_ids: list[str] = []
        for pname in ("flagship", "bulk", "light", "groq_llm", "groq_stt"):
            for mid in cfg["pools"].get(pname, []):
                if mid not in tracked_ids:
                    tracked_ids.append(mid)

        rows = []
        warnings = []
        for mid in tracked_ids:
            lim = cfg["limits"].get(mid, {})
            prov = lim.get("provider", "groq" if "/" in mid or "whisper" in mid else "gemini")
            pkeys = g_keys if prov == "gemini" else q_keys
            active_keys = pkeys if pkeys else [(None, "", "Key #1")]

            for kid, _, klabel in active_keys:
                sk = _slot_key(mid, kid)
                m = st.get("models", {}).get(sk) or {}
                req_ts = [t for t in m.get("req_ts", []) if now - t < 60.0]
                tok_ev = [e for e in m.get("tok_ev", []) if now - e[0] < 60.0]
                aud_ev = [e for e in m.get("aud_ev", []) if now - e[0] < 3600.0]
                # Also merge legacy unkeyed stats into Key #1 so historical single-key counters still display
                leg = st["models"].get(mid) if (kid and klabel == "Key #1") else None
                rpm = len(req_ts) + (len([t for t in leg.get("req_ts", []) if now - t < 60.0]) if leg else 0)
                tpm = int(sum(e[1] for e in tok_ev)) + (int(sum(e[1] for e in leg.get("tok_ev", []) if now - e[0] < 60.0)) if leg else 0)
                rpd = int(m.get("rpd", 0)) + (int(leg.get("rpd", 0)) if leg else 0)
                ash = round(sum(e[1] for e in aud_ev) + (sum(e[1] for e in leg.get("aud_ev", []) if now - e[0] < 3600.0) if leg else 0.0), 1)
                asd = round(float(m.get("asd", 0.0)) + (float(leg.get("asd", 0.0)) if leg else 0.0), 1)
                cu = float(m.get("cooldown_until", 0.0))
                cd = max(0, int(cu - now)) if cu > now else 0

                rpd_lim = lim.get("rpd", 0)
                ash_lim = lim.get("ash", 0)
                asd_lim = lim.get("asd", 0)
                if rpd_lim > 0 and rpd / rpd_lim >= 0.80:
                    warnings.append(f"{klabel} · {mid} at {int(rpd * 100 / rpd_lim)}% daily limit ({rpd}/{rpd_lim} RPD)")
                if ash_lim > 0 and ash / ash_lim >= 0.80:
                    warnings.append(f"{klabel} · {mid} at {int(ash * 100 / ash_lim)}% hourly audio limit ({int(ash)}s/{ash_lim}s)")
                if asd_lim > 0 and asd / asd_lim >= 0.80:
                    warnings.append(f"{klabel} · {mid} at {int(asd * 100 / asd_lim)}% daily audio limit ({int(asd)}s/{asd_lim}s)")

                rows.append({
                    "id": mid,
                    "slot": f"{klabel} · {mid}" if len(active_keys) > 1 else mid,
                    "key_label": klabel,
                    "key_count": len(active_keys),
                    "name": lim.get("name", mid),
                    "provider": prov,
                    "category": lim.get("category", "STT" if "whisper" in mid else "LLM"),
                    "rpm": rpm, "rpm_limit": lim.get("rpm", 0),
                    "tpm": tpm, "tpm_limit": lim.get("tpm", 0),
                    "rpd": rpd, "rpd_limit": rpd_lim,
                    "ash": ash, "ash_limit": ash_lim,
                    "asd": asd, "asd_limit": asd_lim,
                    "cooldown_sec": cd,
                    "cooldown_reason": m.get("cooldown_reason", ""),
                    "usable": lim.get("usable", True),
                    "provider_remaining_req": m.get("provider_remaining_req"),
                    "provider_limit_req": m.get("provider_limit_req"),
                    "provider_remaining_tok": m.get("provider_remaining_tok"),
                    "provider_reset_sec": m.get("provider_reset_sec"),
                    "last_header_ts": m.get("last_header_ts"),
                })

        return {
            "day_utc": st["day"],
            "zero_bill_strict": zero_bill_strict(),
            "auto_purge_cache": auto_purge_enabled(),
            "soft_swap_pct": int(cfg["soft_swap_ratio"] * 100),
            "hard_stop_pct": int(cfg["hard_stop_ratio"] * 100),
            "key_counts": {"gemini": len(g_keys), "groq": len(q_keys)},
            "warnings": warnings[:10],
            "pools": cfg["pools"],
            "models": rows,
        }
