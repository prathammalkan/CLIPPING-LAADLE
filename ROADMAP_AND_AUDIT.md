# ClipForge Studio — Audit, Fixes, Verification & Roadmap

Generated on **2026-11-29** for [CLIPPING-LAADLE](https://github.com/prathammalkan/CLIPPING-LAADLE.git).

---

## 1. Bugs & Regressions Fixed in This Pass

### Backend & Pipeline (`backend/app/`)
- **Data Path & Clipper Audio Resolution (`ffutils.py`)**: Fixed relative `DATA_DIR` resolution against `ROOT_DIR`, exported `FFMPEG`, hardened `safe_data_path()` against empty/root `media/` paths, and added `/api/neon/media/... -> neon_jobs/...` translation so Audio Studio and YouTube upload accept Clipper outputs directly.
- **Audio Cleaner (`audio_cleaner.py`)**: Fixed `SameFileError` crash in `/isolate-vocals` when Demucs is absent, standardized denoised output to 48 kHz + `-14 LUFS`, added per-call UID naming + subprocess timeout + `try/finally` directory cleanup, and guarded against audio-less source videos.
- **Hinglish & Captions (`roman.py`, `captions.py`)**: Normalized Deva/Nukta input to NFD before parsing so NFC nukta codepoints (e.g., `ड़` U+095C) do not leak Devanagari into Hinglish captions; removed English false positives (`gem`, `gems`, `rest`, `bat`) from `_PHONETIC_LOANWORD_MAP`; fixed `_t()` centisecond rollover (`59.996 -> 0:01:00.00`); restored proportional scaling across caption presets under `gameplay_reference`; preserved distinct timestamps at shared word boundaries.
- **Clipper Reframe & Pipeline (`neon_clipper.py`, `reframe.py`, `hooks.py`, `brain.py`)**:
  - Replaced hardcoded `1920x1080` facecam crop coordinates with proportional `_facecam_crop_expr(pos)` (`480p`/`720p`/`1080p`/`4K`, plus `bottom-centre` and `min(iw,ih*3/4)` bounds).
  - Used relative `ass='c.ass':fontsdir=f` inside `ffmpeg_workdir` to prevent Windows `C:/` colon filtergraph quoting failures.
  - Added pre-input `-ss` seeking, silent-WAV extraction fallback when videos lack audio, `sfx_on` mux support on muted sources, lock-protected `rerender_clip` state updates with `?t=` cache-busters, hook clearing, `min_len <= max_len` clamping, chunked streaming upload reads, and ZIP temp cleanup.
  - Added `gameplay_pip` routing & even height enforcement in `reframe.py`, normalized PCM RMS energy -> Z-scores cleanly in `brain.py` (detecting non-negative RMS arrays regardless of `[0..1]` vs `int16` scale), and fixed numpy writable buffer + `blur` top-band rule in `hooks.py`.
- **LLM & Quota Guardrails (`llm.py`, `quota.py`, `model_rate_limits.json`)**: Added Gemma 4 pools (`gemma-4-31b-it`, `gemma-4-26b-a4b-it`) to overflow lists; fixed 95% RPM rounding truncation on 5-RPM models; stopped non-auth per-model cooldowns from blocking an entire key; stopped `snapshot()` from mutating quota state; added `<think>` stripping & multi-block JSON scanning in `_json()`; allowed `LLM_BASE_URL` failover to Gemini/Groq when configured; cooled 401/403 keys cleanly.
- **Motion, ScriptWriter, Art & Skills (`motion.py`, `script_writer.py`, `art_researcher.py`, `reference_dna.json`, `skill_router.py`, `main.py`, `youtube_publisher.py`)**:
  - Wired real VoiceStudio synthesis (`/v1/audio/voices` + `/v1/audio/speech`), isolated per-scene Edge-TTS failures, added Windows <160B `espeak-ng-data` short-path caching for Kokoro, and tightened final scene storage.
  - Prevented `script_writer` from copying `visual_direction` into on-screen `body` or `kicker` into `stat`; normalized freeform camera strings (including `"pull"`/`"pull back"` -> `"zoom_out"`).
  - Mapped Motion style aliases in `reference_dna.json`, scoped SVG/oversized download rejection, fixed `coding != cod` and `instagram != ram` substring collisions in `skill_router.py`, replaced Windows-only Arial fallback/tofu emoji icons in `safezone-review`, and migrated YouTube OAuth from deprecated `oob` to loopback callback + CSRF state check + HTML escaping.

### Dual-Engine Motion & Infrastructure (`motion/`, `docker-compose.yml`, scripts)
- **Motion Visual & Engine Fixes (`lemo_engine.js`, `builder.js`, `herk_cards.js`, `safe.js`, `server.js`, `sheet.py`)**:
  - Fixed unreadable dark-on-dark swatch foreground on `whiteboard_comic` (`#f4f6f8`), prevented mid-word title slicing (`Why Dark Mode Saves OLED B` -> adaptive word wrap), scoped cyber keyword tinting to `cyber_tech`, parameterized CTA brand handles, preserved `say`/`_speech_dur`, fixed `window.TEXTS(t)` bbox objects, and updated `hero`/board layout.
  - Prevented `#s0` Frame 0 blank intro (`immediateRender` / `t=0` entry visibility), shrank HyperFrames oversized `.headline` + enabled `overflow-wrap: anywhere` to stop right-edge word clipping, awaited `.scene iframe` readiness when cards are present, and wired `stageSceneArt` + `scene-art` Ken Burns layer.
  - Added 10 Lemo palettes to `safe.js` (and exported `ass`), prevented `loadRootEnv()` from clobbering runtime env vars, added real `256x256` NVENC probe, LAN CORS matching, safe Windows delayed `build_*` cleanup on Chromium file locks, `empty` storyboard guard, and structured `chrome`/`hf`/`lemo`/`nvenc` booleans on `/doctor`.
  - Added `.dockerignore`, `shm_size: "2gb"` in `docker-compose.yml`, `fonts-noto-color-emoji` in `motion/Dockerfile`, source timestamp rebuild checks in `start.ps1 -Share`, and failure/process-group cleanup in `start.sh` / `stop.sh`.

### Frontend PWA (`frontend/`)
- **Critical Crash & UI Fixes**: Added missing `timely` entry to `CAPTION_STYLES` in `constants.js`; unlocked `#settings` route when backend is offline (`Offline.jsx` + `App.jsx`); fixed Service Worker (`sw.js` + `main.jsx` + `App.jsx`) premature `skipWaiting`, HTTP >= 500 offline fallback, first-load reload avoidance, and waiting-worker update message delivery.
- **Workflow & Mobile Responsiveness**: Fixed `NeonClipCard` stale closures, wired `SafeZoneToggle` (`tiktok`/`reels`/`shorts` distinct overlay guides), wired facecam + hook clearing on re-render, added in-card Audio Denoise/Vocal Isolation buttons, guarded duration bounds & Archive Art `Escape`/saves in `Motion.jsx`, loaded dynamic ScriptWriter templates, added Audio & Motion Doctor status card in `Settings`, avoided automatic Gemini quota burn on Settings mount, and fixed mobile `390x844` grid/scene/nav layout.

---

## 2. Removals Performed
- Removed personal/single-creator monitor scripts (`scripts/monitor_mythpat.py`, `scripts/monitor_speeduniverse.py`).
- Removed untracked `backend/cookies.txt`, dead unused `frontend/src/NeonClipper.jsx`, and orphaned `.pyc` bytecode caches without matching source files.

---

## 3. Verification Summary

| Layer | Scope Verified | Outcome |
|---|---|---|
| **Motion Unit Suite** (`node motion/test.js`) | 42 HF+GSAP & Lemo-Core builds, Herk card slot injection, Safe Mode Lemo ASS, `whiteboard_comic` swatch, Lemo `TEXTS()` bbox schema | **Pass** (`ok 42 combinations + herk_cards + safe + Lemo TEXTS`) |
| **Backend Unit & API Suite** (`unittest backend/tests/test_clipforge.py -v`) | 19 tests: env loading, path traversal guards, 12 caption presets, heatmap/moment picking, FastAPI routes, Roman NFC nukta, RMS->Z normalization, quota RPM rounding, `<think>` JSON extraction, word boundaries, YouTube XSS escaping, FFmpeg vocal-isolation fallback | **Pass** (`19/19 OK`) |
| **Frontend Production Build** (`npm run build`) | Vite 5.4.21 bundle (`42 modules`) | **Pass** (0 errors) |
| **Live 3-Service E2E Run** (`:3000`, `:8000`, `:5173`) | 720p gameplay upload + Hinglish Edge-TTS speech + Groq Whisper + SSE events -> 1080x1920 `timely` clip -> `split`/`hormozi` re-render -> SEO kit (10 titles) -> 1280x720 JPG thumbnail -> ZIP download -> Audio Enhance (`48kHz`) & Vocal Isolation -> AI ScriptWriter -> Lemo `whiteboard_comic` final (`720x1280`, 30.34s, audio+video) -> HyperFrames `kinetic` demo (`540x960`, 6.00s) -> SafeZone 3-platform sheet -> Herk card HTML -> Mistake detector -> `MOTION.md` | **Pass** (Outputs verified via `ffprobe` + visual PNG/JPG frame inspection) |
| **Live Browser PWA** (`1440x900` & `390x844`) | Home intent router, Gameplay Clipper job + SafeZone + Style + SEO drawers, ScriptWriter, 406 Motion Cards modal & live card iframe, Motion preview scrubber + Final `<video>`, Settings Check Motion Engine & Quota Monitor, manifest/SW, zero console/page errors, zero mobile horizontal overflow | **Pass** |

---

## 4. Recommended Future Roadmap (Upgrades, Modifications, Removals)

### Phase 1 — Quick UX & Reliability Wins
- **Clean Frame Thumbnails**: Upgrade `/api/neon/jobs/{id}/thumbnail` to extract frames from uncaptioned `source` timestamps (when source remains cached) so YouTube thumbnails don't inherit burned-in vertical subtitles.
- **Mobile Preset Pill Wrapping**: Shorten `"Podcast / Talking Head (AI Hooks + Face Track)"` pill label to `"Podcast (Hooks + Track)"` in `GameplayClipper.jsx` so pills wrap two-up cleanly on narrow `360–390px` screens.
- **Playwright Automated Browser Smoke Test**: Add a `frontend` Playwright smoke script checking `/`, `#clipper`, `#motion`, `#settings` and `390x844` overflow on CI/pre-release.

### Phase 2 — Media & Engine Upgrades
- **Upgrade HyperFrames CLI**: `hyperframes doctor` reported `0.9.65 -> 0.9.106` available; test and bump `motion/package.json` dependency after validating composition compatibility.
- **Persistent Job & Project Queue**: Move `neon_clipper` and `motion.py` background job tracking from JSON polling / in-memory dicts to lightweight SQLite (`aiosqlite` / stdlib `sqlite3`) with automatic resumption of paused quota jobs (`QuotaPausedError`) via scheduler.
- **Direct Batch Audio Studio Tab / View**: Expose a dedicated drag-and-drop Audio Mastering drawer (Denoise, Vocal Isolation, Herk Mistake Cutter EDL preview) for arbitrary uploaded files, rather than only per-clip buttons & Settings diagnostics.

### Phase 3 — Planned Removals & Cleanup
- **Deprecate Legacy Safe-Mode Fallback Styling Differences**: Once headless Chromium is guaranteed in Docker and desktop setups (`motion/Dockerfile` + `setup.*`), limit `safe.js` strictly to explicit `--safe-mode` flags or unify its ASS geometry with `lemo_engine.js`.
- **Consolidate Media URL Prefixes**: Migrate Clipper clip URLs from `/api/neon/media/{job}/...` to standard `/media/neon_jobs/{job}/...` (keeping `/api/neon/media/` as a thin legacy alias) so every backend service shares one URL convention.

### Phase 4 — Cross-Device & Packaging
- **PWA Push / Background Notifications**: Notify mobile PWA users when long 1080p NVENC/Lemo renders finish while the tab is backgrounded.
- **Prebuilt Container Images (GHCR)**: Publish multi-arch `frontend`, `backend`, and `motion` images alongside `docker-compose.yml` for one-command `docker compose up` without local Node/Python build steps.

---

## 5. Chief AI ScriptWriter & Bilingual Hindi/Hinglish Motion Reel Upgrade (Pass 2)

### Architecture & Craft Upgrades
- **Chief Showrunner Backend (`backend/app/script_writer.py`)**: Replaced the legacy 4-card template flow with 10 `SHOWRUNNER_PRESETS` (`auto` Chief AI Auto-Direct default, `story_mythology`, `doc_vox`, `explainer_3d`, `cyber_tech`, `investigation`, `minimal_apple`, `vector_motion`, `blueprint`, `poetic_miniature`). Added 3-stage Showrunner planning -> bilingual choreography -> QC diversification (`shot_type`, `sfx`, `camera`, Hindi Devanagari `say` / `say_tts` paired 1-to-1 with Hinglish Roman `caption`), automatic Devanagari TTS normalization when overflow models return Latin Hinglish, and automatic Visual Bible + CC0 archive + AI artwork + 406 Herk Motion Card orchestration on `/api/scriptwriter/send-to-studio`.
- **Hindi Audio + Voice-Projected Hinglish Captions (`backend/app/motion.py`, `backend/app/sfx_engine.py`, `backend/app/llm.py`)**: Added `hindi_hinglish` mode, `_clean_tts_text()`, and `_project_caption_words()` so Edge-TTS speaks clean Devanagari Hindi (`hi-IN-MadhurNeural` / `hi-IN-SwaraNeural`) while projecting word boundaries cleanly onto Hinglish `_caption_words` karaoke subtitles. Added Edge-TTS `Semaphore(2)` + 3-attempt backoff retry (eliminating burst websocket silent scene drops), per-scene SFX cue honoring in `sfx_engine.motion_sfx_events()`, and 3-failure transient Gemini->Groq fast failover in `llm.py`.
- **$0 Reliable Art Fallback (`backend/app/art_researcher.py`)**: Added fast 429/402 cooldown caches for billing-restricted raster APIs, parallel Met Museum + Openverse + Wikimedia search, and `$0` sanitized layered AI Vector SVG scene artwork (`_generate_ai_vector_svg`) so multi-scene reels build cohesive illustrations consistently without stalling.
- **Dynamic Motion Shot Choreography (`motion/lemo_engine.js`, `motion/builder.js`, `frontend/src/ScriptWriter.jsx`, `frontend/src/Motion.jsx`)**: Replaced repeating static scene templates with dynamic Canvas2D & HyperFrames shot renderers (`comparison`, `diagram_flow`, `stat_counter`, `timeline`, `code_terminal`, `drawKaraokePill`), removed spurious word matches (`switch` -> Cisco) and watermarks in `cyber_tech`, fixed dark-on-dark scrim contrast for `vox_paper` when scene artwork is present, and upgraded `ScriptWriter.jsx` & `Motion.jsx` to expose Director Plan metadata, Shot Type, Spoken Audio, and Hinglish Karaoke Captions.
