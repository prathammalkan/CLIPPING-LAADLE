"""Zero-Bill Multi-Provider LLM & Vision Router with Hard Rate-Limiting & Auto-Swapping:
Pools: Flagship Gemini (120 RPD) | High-RPD Flash Lite (1,000 RPD) | Ultra-High-RPD Gemma 4 (28,800 RPD)
| Groq Overflow (3,000 RPD) | Optional Free Cloud (Cerebras, Mistral, OpenRouter :free) | Local Ollama."""
from __future__ import annotations
import base64
import json
import logging
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import httpx
from . import quota, roman

log = logging.getLogger(__name__)

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"
DEFAULT_FAST_MODEL = "gemini-3.5-flash-lite"
GROQ_BASE = "https://api.groq.com/openai/v1"

# Optional $0-bill free cloud OpenAI-compatible overflow providers (no credit card required)
FREE_CLOUD_PROVIDERS = (
    ("CEREBRAS_API_KEY", "https://api.cerebras.ai/v1", "qwen-3-32b", "Cerebras"),
    ("MISTRAL_API_KEY", "https://api.mistral.ai/v1", "mistral-small-latest", "Mistral"),
    ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1", "meta-llama/llama-3.3-70b-instruct:free", "OpenRouter"),
)

_lock = threading.Lock()
_client_cache: dict[str, object] = {}
_last_engine: str = ""


def last_engine() -> str:
    with _lock:
        return _last_engine


def _set_engine(label: str) -> None:
    global _last_engine
    with _lock:
        _last_engine = label


def reset_cache() -> None:
    with _lock:
        _client_cache.clear()


def _est_tokens(prompt: str, images: list[bytes] | None = None, out_est: int = 800) -> int:
    img_toks = len(images or []) * 300
    return max(100, len(prompt or "") // 4 + img_toks + out_est)


def _get_gemini_client(key: str, timeout_ms: int = 45000):
    cache_k = f"{key}:{timeout_ms}"
    with _lock:
        c = _client_cache.get(cache_k)
        if c is not None:
            return c
    from google import genai
    from google.genai import types
    c = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=timeout_ms))
    with _lock:
        _client_cache[cache_k] = c
    return c


def _groq_key() -> str:
    keys = quota.get_provider_keys("groq")
    if keys:
        return keys[0][1]
    raw = (os.getenv("GROQ_API_KEY") or os.getenv("STT_API_KEY") or "").strip()
    return quota._split_keys(raw)[0] if quota._split_keys(raw) else ""


def _check_gemini_blocked(resp) -> None:
    pf = getattr(resp, "prompt_feedback", None)
    br = getattr(pf, "block_reason", None)
    if br and str(br) not in ("None", "BLOCK_REASON_UNSPECIFIED", "0"):
        raise RuntimeError(f"Gemini blocked prompt ({br})")
    cands = getattr(resp, "candidates", None) or []
    if cands:
        fr = str(getattr(cands[0], "finish_reason", "") or "")
        if any(tok in fr.upper() for tok in ("SAFETY", "PROHIBITED", "RECITATION", "BLOCKLIST")):
            raise RuntimeError(f"Gemini blocked output ({fr})")


def _call_gemini_model(
    key: str,
    model: str,
    prompt: str,
    json_mode: bool = True,
    images: list[bytes] | None = None,
    timeout_ms: int = 20000,
    key_id: str | None = None,
    key_label: str = "",
) -> str:
    from google.genai import types
    eff_timeout = max(timeout_ms, 30000) if images else timeout_ms
    client = _get_gemini_client(key, timeout_ms=eff_timeout)
    # Gemma 4 models do not support response_mime_type="application/json" on AI Studio -> parse JSON cleanly from text!
    is_gemma = model.lower().startswith("gemma-")
    if json_mode and not is_gemma:
        cfg = types.GenerateContentConfig(response_mime_type="application/json", temperature=0.3)
    else:
        cfg = types.GenerateContentConfig(temperature=0.3 if json_mode else 0.4)

    contents: list = [prompt]
    if images:
        for img in images:
            contents.append(types.Part.from_bytes(data=img, mime_type="image/jpeg"))

    est = _est_tokens(prompt, images)
    try:
        resp = client.models.generate_content(model=model, contents=contents, config=cfg)
        _check_gemini_blocked(resp)
        quota.record_llm(model, est, key_id=key_id)
        tag = f" ({key_label})" if key_label and key_label != "Key #1" else ""
        _set_engine((f"Gemini {model}" if not is_gemma else f"Gemma {model}") + tag)
        return resp.text or ""
    except Exception as e:
        s = str(e)
        if any(x in s for x in ("API_KEY_INVALID", "PERMISSION_DENIED", "API key not valid")):
            quota.mark_cooldown(model, 3600, "invalid API key", key_id=key_id)
            raise RuntimeError(s[:220]) from e
        if "Gemini blocked" in s:
            raise RuntimeError(s[:220]) from e
        if "404" in s or "NOT_FOUND" in s:
            quota.mark_cooldown(model, 3600 * 12, "404 unavailable", key_id=key_id)
        elif "429" in s or "RESOURCE_EXHAUSTED" in s:
            if any(k in s.lower() for k in ("perday", "per day", "daily")):
                quota.mark_cooldown(model, 3600 * 6, "daily quota reached", key_id=key_id)
            else:
                quota.mark_cooldown(model, 65, "429 RPM/TPM", key_id=key_id)
        elif any(x in s.lower() for x in ("504", "503", "500", "502", "deadline", "unavailable", "timeout", "timed out")):
            quota.mark_cooldown(model, 120, "504/503/timeout busy", key_id=key_id)
        raise


def _ask_openai_compat(
    base: str,
    key: str,
    model: str,
    prompt: str,
    json_mode: bool = True,
    expect_list: bool = False,
    provider_label: str | None = None,
    track_quota: bool = False,
    key_id: str | None = None,
    key_label: str = "",
) -> str:
    url = base.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {key or 'x'}"}
    messages = [{"role": "user", "content": prompt}]

    if json_mode and not expect_list:
        attempts = [{"temperature": 0.3, "response_format": {"type": "json_object"}}, {}]
    elif json_mode and expect_list:
        attempts = [{"temperature": 0.3}, {}]
    else:
        attempts = [{"temperature": 0.4}, {}]

    est = _est_tokens(prompt)
    last_err = None
    for extra in attempts:
        for retry in range(2):
            try:
                r = httpx.post(url, timeout=120, headers=headers, json={"model": model, "messages": messages, **extra})
                if r.status_code in (401, 403):
                    if track_quota:
                        quota.mark_cooldown(model, 3600, f"HTTP {r.status_code} invalid key", key_id=key_id)
                    raise RuntimeError(f"API key rejected ({r.status_code}) for {model}")
                if r.status_code == 404:
                    if track_quota:
                        quota.mark_cooldown(model, 3600 * 12, "404 unavailable", key_id=key_id)
                    raise RuntimeError(f"Model not found ({r.status_code}): {model}")
                if r.status_code in (400, 422) and extra:
                    last_err = r.text[:250]
                    break
                if r.status_code == 429:
                    if track_quota:
                        quota.mark_cooldown(model, 65, "429 rate-limit", key_id=key_id)
                    raise RuntimeError(f"HTTP 429 rate-limited on {model}")
                if r.status_code in (500, 502, 503, 504):
                    if track_quota:
                        quota.mark_cooldown(model, 90, f"HTTP {r.status_code}", key_id=key_id)
                    last_err = f"HTTP {r.status_code}: {r.text[:180]}"
                    if retry == 0:
                        time.sleep(2.0)
                        continue
                    raise RuntimeError(last_err)
                r.raise_for_status()
                if track_quota:
                    quota.record_llm(model, est, key_id=key_id)
                    quota.record_provider_headers("groq" if "groq.com" in base else "custom", key_id, model, dict(r.headers))
                lbl = provider_label or ("Groq" if "groq.com" in base else "Custom")
                tag = f" ({key_label})" if key_label and key_label != "Key #1" else ""
                _set_engine(f"{lbl} {model}{tag}")
                return r.json()["choices"][0]["message"]["content"]
            except httpx.HTTPError as e:
                last_err = str(e)
                if retry == 1:
                    if track_quota:
                        quota.mark_cooldown(model, 60, "network error", key_id=key_id)
                    raise RuntimeError(f"LLM network error ({model}): {last_err}") from e
                time.sleep(1.5)
    raise RuntimeError(f"LLM request failed ({model}): {last_err}")


def _ask_free_cloud_overflow(prompt: str, json_mode: bool = True, expect_list: bool = False) -> str | None:
    """Try optional user-configured $0-bill cloud APIs (Cerebras, Mistral Free, OpenRouter :free)."""
    for env_k, base, model, lbl in FREE_CLOUD_PROVIDERS:
        k = (os.getenv(env_k) or "").strip()
        if not k:
            continue
        try:
            return _ask_openai_compat(base, k, model, prompt, json_mode=json_mode, expect_list=expect_list, provider_label=lbl)
        except Exception as e:
            log.warning("%s overflow failed (%s)", lbl, str(e)[:140])
    return None


def omniroute_url() -> str:
    return (os.getenv("OMNIROUTE_URL") or "http://127.0.0.1:20128/v1").strip().rstrip("/")


def omniroute_enabled() -> bool:
    return (os.getenv("OMNIROUTE_ENABLED") or "0").strip().lower() in ("1", "true", "yes", "on")


def omniroute_status(timeout: float = 1.0) -> dict:
    """Probe optional external OmniRoute gateway (:20128) cleanly."""
    url = omniroute_url()
    model = (os.getenv("OMNIROUTE_MODEL") or "auto").strip()
    key = (os.getenv("OMNIROUTE_API_KEY") or "").strip()
    hdrs = {"Authorization": f"Bearer {key}"} if key else {}
    try:
        r = httpx.get(f"{url}/models", headers=hdrs, timeout=httpx.Timeout(timeout, connect=0.8))
        if r.status_code == 200:
            data = r.json() if "json" in (r.headers.get("content-type") or "") else {}
            models = data.get("data") if isinstance(data, dict) else []
            cnt = len(models or [])
            return {"ok": True, "reachable": True, "enabled": omniroute_enabled(), "url": url, "model": model, "model_count": cnt, "models_count": cnt}
        return {"ok": False, "reachable": False, "enabled": omniroute_enabled(), "url": url, "model": model, "model_count": 0, "error": f"HTTP {r.status_code}"}
    except Exception as e:
        return {"ok": False, "reachable": False, "enabled": omniroute_enabled(), "url": url, "model": model, "model_count": 0, "error": str(e)[:140]}


def _try_omniroute_chat(prompt: str, json_mode: bool = True, expect_list: bool = False, images: list[bytes] | None = None) -> str | None:
    """Optional external OmniRoute (:20128) gateway call when explicitly enabled — fast connect timeout & silent fallback."""
    if not omniroute_enabled():
        return None
    url = omniroute_url()
    key = (os.getenv("OMNIROUTE_API_KEY") or "omniroute").strip()
    model = (os.getenv("OMNIROUTE_MODEL") or "auto").strip()
    try:
        if images:
            content: list | str = [{"type": "text", "text": prompt}]
            for img in images:
                content.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(img).decode("ascii")}})
        else:
            content = prompt
        body: dict = {"model": model, "messages": [{"role": "user", "content": content}], "temperature": 0.3}
        if json_mode and not expect_list and not images:
            body["response_format"] = {"type": "json_object"}
        r = httpx.post(
            f"{url}/chat/completions",
            timeout=httpx.Timeout(75.0, connect=1.2),
            headers={"Authorization": f"Bearer {key}"},
            json=body,
        )
        if r.status_code == 200:
            _set_engine(f"OmniRoute {model}")
            return r.json()["choices"][0]["message"]["content"]
        return None
    except Exception as e:
        log.warning("OmniRoute optional gateway skipped (%s) -> falling back to native router", str(e)[:120])
        return None


def _ask(prompt: str, json_mode: bool = True, fast: bool = False, expect_list: bool = False, tier: str | None = None) -> str:
    """$0-Bill Multi-Key Sequential Auto-Swapping LLM Router:
    Rotates Key #1 -> Key #2 -> Key #3 cleanly at 85% soft-cap, hard-stops at 95% with QuotaPausedError
    (preserving local checkpoints so job resumes with 0 wasted quota!)."""
    or_res = _try_omniroute_chat(prompt, json_mode=json_mode, expect_list=expect_list)
    if or_res is not None:
        return or_res

    g_keys = quota.get_provider_keys("gemini")
    q_keys = quota.get_provider_keys("groq")
    base = (os.getenv("LLM_BASE_URL") or "").strip()
    if base:
        model = (os.getenv("LLM_MODEL") or "qwen2.5:7b").strip()
        try:
            return _ask_openai_compat(base, os.getenv("LLM_API_KEY") or _groq_key() or "x", model, prompt, json_mode=json_mode, expect_list=expect_list)
        except Exception as e:
            if not (g_keys or q_keys):
                raise
            log.warning("Custom LLM_BASE_URL skipped (%s); falling back to Gemini/Groq", str(e)[:120])

    eff_tier = tier or ("bulk" if fast else "flagship")
    est = _est_tokens(prompt)

    pref_primary = (os.getenv("LLM_MODEL") or DEFAULT_GEMINI_MODEL).strip()
    if pref_primary == "gemini-2.5-flash":
        pref_primary = DEFAULT_GEMINI_MODEL
    pref_fast = (os.getenv("LLM_FAST_MODEL") or DEFAULT_FAST_MODEL).strip()

    if eff_tier == "light":
        gem_pools = ["bulk", "light"]
        pref = pref_fast
        req_timeout = 12000
    elif eff_tier == "bulk":
        gem_pools = ["bulk", "flagship"]
        pref = pref_fast
        req_timeout = 15000
    else:
        gem_pools = ["flagship", "bulk"]
        pref = pref_primary
        req_timeout = 24000

    last_err = None
    bad_g_keys: set[str] = set()
    bad_q_keys: set[str] = set()
    transient_gem_fails = 0

    # 1. Try eligible Gemini / Gemma (key, model) pairs sequentially under 85%/95% free-tier caps
    if g_keys:
        pairs = quota.pick_key_model_pairs("gemini", gem_pools, est_tokens=est, preferred_first=pref)
        for kid, gkey, klabel, mid in pairs:
            if kid in bad_g_keys:
                continue
            try:
                return _call_gemini_model(
                    gkey, mid, prompt, json_mode=json_mode, timeout_ms=req_timeout,
                    key_id=kid, key_label=klabel,
                )
            except Exception as e:
                last_err = e
                s = str(e)
                log.warning("Auto-swapping past %s %s (%s)", klabel, mid, s[:140])
                if any(x in s for x in ("API_KEY_INVALID", "PERMISSION_DENIED", "API key not valid")):
                    bad_g_keys.add(kid)
                elif "Gemini blocked" in s:
                    break
                elif any(x in s.lower() for x in ("503", "504", "500", "502", "deadline", "unavailable", "timeout", "timed out")):
                    transient_gem_fails += 1
                    # Failover quickly to Groq when Gemini endpoints are overloaded
                    if q_keys and transient_gem_fails >= 3:
                        log.warning("Gemini degraded (%d transient failures); fast failing over to Groq", transient_gem_fails)
                        break

    # 2. Try eligible Groq LLM overflow (key, model) pairs sequentially under free-tier caps
    if q_keys:
        qpairs = quota.pick_key_model_pairs("groq", ["groq_llm"], est_tokens=est)
        for kid, qkey, klabel, gmid in qpairs:
            if kid in bad_q_keys:
                continue
            try:
                return _ask_openai_compat(
                    GROQ_BASE, qkey, gmid, prompt, json_mode=json_mode, expect_list=expect_list,
                    provider_label="Groq", track_quota=True, key_id=kid, key_label=klabel,
                )
            except Exception as e:
                last_err = e
                log.warning("Auto-swapping past Groq %s %s (%s)", klabel, gmid, str(e)[:140])
                if "401" in str(e) or "403" in str(e):
                    bad_q_keys.add(kid)

    # 3. Try optional $0-bill free cloud alternatives (Cerebras, Mistral Free, OpenRouter :free)
    extra = _ask_free_cloud_overflow(prompt, json_mode=json_mode, expect_list=expect_list)
    if extra is not None:
        return extra

    has_free_overflow = any((os.getenv(k) or "").strip() for k, _, _, _ in FREE_CLOUD_PROVIDERS)
    if not g_keys and not q_keys:
        if has_free_overflow:
            raise RuntimeError(f"Configured overflow LLM providers failed ({last_err or 'no response'}). Check your API keys or rate limits.")
        raise RuntimeError("No Gemini or Groq API key set. Open Settings and add a free key (aistudio.google.com or console.groq.com).")

    # All configured free keys/models hit 95% hard-stop or cooldown -> raise QuotaPausedError so job pauses & preserves local checkpoint!
    eta = min(
        quota.next_reset_seconds("gemini", gem_pools) if g_keys else 3600,
        quota.next_reset_seconds("groq", ["groq_llm"]) if q_keys else 3600,
    )
    mins = max(1, (eta + 59) // 60)
    eta_txt = f"~{eta}s" if eta < 120 else f"~{mins} min"
    raise quota.QuotaPausedError(
        f"Paused at 95% $0-bill safety cap across all configured keys (resets in {eta_txt}). Local cache saved — click Resume later!",
        reset_in_sec=eta,
        provider="llm",
        reason=str(last_err)[:140] if last_err else "95% free-tier cap",
    )


def ask(prompt: str, json_mode: bool = False, fast: bool = False, expect_list: bool = False, tier: str | None = None) -> str:
    """Public text LLM call with optional OmniRoute gateway + $0-bill multi-key fallback."""
    return _ask(prompt, json_mode=json_mode, fast=fast, expect_list=expect_list, tier=tier)


def see_images(prompt: str, images: list[bytes], json_mode: bool = True) -> str:
    """Multimodal vision call rotating sequentially across eligible Vision-capable Gemini (key, model) pairs."""
    if not images:
        return _ask(prompt, json_mode=json_mode, tier="flagship")
    or_vis = _try_omniroute_chat(prompt, json_mode=json_mode, images=images)
    if or_vis is not None:
        return or_vis
    g_keys = quota.get_provider_keys("gemini")
    if g_keys:
        est = _est_tokens(prompt, images)
        pref = (os.getenv("LLM_MODEL") or DEFAULT_GEMINI_MODEL).strip()
        if pref == "gemini-2.5-flash":
            pref = DEFAULT_GEMINI_MODEL
        pairs = quota.pick_key_model_pairs("gemini", ["flagship", "bulk"], est_tokens=est, preferred_first=pref)
        last_err = None
        bad_g_keys: set[str] = set()
        for kid, gkey, klabel, mid in pairs:
            if kid in bad_g_keys or mid.startswith("gemma-"):
                continue
            try:
                return _call_gemini_model(
                    gkey, mid, prompt, json_mode=json_mode, images=images,
                    key_id=kid, key_label=klabel,
                )
            except Exception as e:
                last_err = e
                s = str(e)
                log.warning("Vision auto-swapping past %s %s (%s)", klabel, mid, s[:140])
                if any(x in s for x in ("API_KEY_INVALID", "PERMISSION_DENIED", "API key not valid")):
                    bad_g_keys.add(kid)
                elif "Gemini blocked" in s:
                    raise
        if last_err is not None:
            eta = quota.next_reset_seconds("gemini", ["flagship", "bulk"])
            raise quota.QuotaPausedError(
                f"Vision models hit free-tier cap (resets in ~{max(1, (eta + 59) // 60)} min): {str(last_err)[:140]}",
                reset_in_sec=eta,
                provider="gemini_vision",
            )
        raise RuntimeError("Vision models at free-tier limit/busy")

    base = (os.getenv("LLM_BASE_URL") or "").strip()
    if base:
        parts = [{"type": "text", "text": prompt}] + [
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(im).decode()}}
            for im in images
        ]
        r = httpx.post(
            base.rstrip("/") + "/chat/completions",
            timeout=150,
            headers={"Authorization": "Bearer " + (os.getenv("LLM_API_KEY") or "x")},
            json={"model": os.getenv("LLM_MODEL", "gpt-4o-mini"), "messages": [{"role": "user", "content": parts}]},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    raise RuntimeError("Vision requires GEMINI_API_KEY")


def _extract_all_balanced(text: str) -> list[str]:
    """Scan for balanced JSON objects/arrays in text cleanly (handling reasoning <think> blocks & prose brackets)."""
    cleaned = re.sub(r"<think>[\s\S]*?</think>", " ", text or "", flags=re.I)
    starts = []
    for i, ch in enumerate(cleaned):
        if ch in "{[":
            starts.append((i, ch, "}" if ch == "{" else "]"))

    found: list[str] = []
    skip_until = -1
    for idx, start_ch, end_ch in starts:
        if idx < skip_until:
            continue
        depth = 0
        in_str = False
        esc = False
        for i in range(idx, len(cleaned)):
            ch = cleaned[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == start_ch:
                    depth += 1
                elif ch == end_ch:
                    depth -= 1
                    if depth == 0:
                        snip = cleaned[idx : i + 1]
                        if (start_ch == "[" and re.fullmatch(r"\[\s*\d+(?:\s*,\s*\d+)*\s*\]", snip)):
                            break
                        found.append(snip)
                        skip_until = i + 1
                        break
    return found


def _json(text: str, expect_list: bool = False):
    t = re.sub(r"<think>[\s\S]*?</think>", " ", (text or "").strip(), flags=re.I)
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t.strip(), flags=re.M).strip()
    candidates = [t] + _extract_all_balanced(t)
    for candidate in candidates:
        if not candidate:
            continue
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict):
                if "items" in obj and len(obj) == 1 and isinstance(obj["items"], list):
                    return obj["items"]
                if expect_list and len(obj) == 1:
                    val = next(iter(obj.values()))
                    if isinstance(val, list):
                        return val
                if expect_list:
                    for key in ("clips", "items", "windows", "scores", "words", "results", "data"):
                        if isinstance(obj.get(key), list):
                            return obj[key]
            return obj
        except Exception:
            continue
    raise ValueError(f"AI returned no valid JSON (preview: {(text or '')[:160]!r})")


def ask_json(prompt: str, fast: bool = False, expect_list: bool = False, tier: str | None = None):
    return _json(_ask(prompt, json_mode=True, fast=fast, expect_list=expect_list, tier=tier), expect_list=expect_list)


def see_json(prompt: str, images: list[bytes], expect_list: bool = False):
    return _json(see_images(prompt, images, json_mode=True), expect_list=expect_list)


def _chunked(items: list[str], size: int, make_prompt, fallback_fn, tier: str = "light", workers: int = 2) -> tuple[list[str], bool]:
    chunks = [items[i : i + size] for i in range(0, len(items), size)]
    used_fallback = False

    def one(ch: list[str]) -> tuple[list[str], bool]:
        try:
            r = _json(_ask(make_prompt(ch), json_mode=True, expect_list=True, tier=tier), expect_list=True)
            if isinstance(r, list) and len(r) == len(ch):
                return [str(x) for x in r], False
        except quota.QuotaPausedError:
            # Preserve the checkpoint pause instead of silently degrading captions.
            raise
        except Exception as e:
            log.warning("LLM chunked call failed (%s); falling back", str(e)[:140])
        return [fallback_fn(x) for x in ch], True

    with ThreadPoolExecutor(workers) as ex:
        parts = list(ex.map(one, chunks))
    out: list[str] = []
    for res, fb in parts:
        out.extend(res)
        if fb:
            used_fallback = True
    return out, used_fallback


def romanize_checked(tokens: list[str]) -> tuple[list[str], bool]:
    """Hindi/Devanagari/Urdu -> natural WhatsApp Hinglish with English-loanword restoration + PeakCut fallback."""
    if not any(roman.needs_roman(t) or not roman.drawable(t) for t in tokens):
        return list(tokens), False
    res, fb = _chunked(
        tokens,
        75,
        lambda ch: (
            "Convert each token to natural WhatsApp Hinglish: Hindi/Urdu written in English letters the way Indian creators type "
            "(kaise, mujhe, nahi, aap, hai, bhai, kya, matlab, bahut, ekdam, maze). "
            "IMPORTANT ENGLISH-LOANWORD RULE: When Hindi audio contains English/gaming/tech/YouTube words written phonetically in Devanagari, "
            "restore their PROPER English spelling instead of phonetic Hindi spelling! Examples: "
            "गेम->game, गेम्स->games, प्लेस्टेशन->PlayStation, पीएस5->PS5, एक्सबॉक्स->Xbox, माइनक्राफ्ट->Minecraft, जीटीए->GTA, "
            "कार->car, पुलिस->police, मिशन->mission, गन->gun, किल->kill, वेपन->weapon, हेलीकॉप्टर->helicopter, बैंक->bank, रॉबरी->robbery, "
            "अप्लोड->upload, वीडियो->video, सब्सक्राइब->subscribe, राइट->right, लेफ्ट->left, एंटर->enter, ब्लॉक->block, "
            "चेकपॉइंट->checkpoint, नाइस->nice, गाइज/गैस->guys, वाट्सअप->what's up, गेमिंग->gaming, स्टंट->stunt, चैलेंज->challenge, शॉर्ट्स->Shorts. "
            "NEVER translate actual Hindi words into English meanings (keep 'aaj', 'hum', 'khelne', 'jaa', 'rahe', 'hain' in Hinglish!). "
            f"Keep EXACTLY {len(ch)} items, 1:1 per input token. Return ONLY a JSON list of {len(ch)} strings.\n"
            "Tokens: " + json.dumps(ch, ensure_ascii=False)
        ),
        fallback_fn=roman.to_roman,
        tier="light",
    )
    cleaned = [roman.to_roman(x) if not roman.drawable(x) else roman.clean_hinglish_token(x) for x in res]
    return cleaned, fb


def romanize(tokens: list[str]) -> list[str]:
    return romanize_checked(tokens)[0]


def translate_checked(sentences: list[str], target: str = "English") -> tuple[list[str], bool]:
    """Translate lines contextually using high-RPD Flash Lite (1,000 RPD!). Returns (lines, used_fallback)."""
    return _chunked(
        sentences,
        35,
        lambda ch: (
            f"Translate each line to natural, punchy viral {target} subtitles (NOT phonetic transliteration). "
            f"Keep EXACTLY {len(ch)} items, one per input line, never merge or split. "
            "Return ONLY a JSON list of strings.\nLines: " + json.dumps(ch, ensure_ascii=False)
        ),
        fallback_fn=lambda x: x,
        tier="bulk",
    )


def translate(sentences: list[str], target: str = "English") -> list[str]:
    return translate_checked(sentences, target=target)[0]


def studio_text(transcript: str) -> dict:
    return ask_json(
        'From this transcript return ONLY JSON: {"titles":[10 viral YouTube titles <=60 chars],'
        '"thumbnail_texts":[5 punchy 2-4 word ALL CAPS thumbnail texts],'
        '"description":str,"chapters":[{"time":"mm:ss","title":str}],"tags":[str]}\n'
        + transcript[:75000],
        tier="bulk",
    )


def test_gemini_live() -> tuple[bool, str]:
    """Fast 12s-bounded live check across configured Gemini keys using high-RPD fast pool first."""
    g_keys = quota.get_provider_keys("gemini")
    if not g_keys:
        return False, "not set"
    fast = (os.getenv("LLM_FAST_MODEL") or DEFAULT_FAST_MODEL).strip()
    primary = (os.getenv("LLM_MODEL") or DEFAULT_GEMINI_MODEL).strip()
    if primary == "gemini-2.5-flash":
        primary = DEFAULT_GEMINI_MODEL
    last_err = ""
    for kid, key, klabel in g_keys:
        for m in (fast, primary):
            try:
                t0 = time.time()
                _call_gemini_model(key, m, 'Return ONLY JSON: {"ok":true}', json_mode=True, timeout_ms=12000, key_id=kid, key_label=klabel)
                dt = time.time() - t0
                kcnt = f" · {len(g_keys)} keys active" if len(g_keys) > 1 else ""
                return True, f"live OK ({klabel} {m}, {dt:.1f}s{kcnt})"
            except Exception as e:
                last_err = str(e)[:180]
                if any(x in last_err for x in ("API_KEY_INVALID", "PERMISSION_DENIED", "API key not valid")):
                    break
    return False, last_err
