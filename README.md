# ClipForge Studio (`CLIPPING-LAADLE`)

Portable, zero-bill, GPU-accelerated **Progressive Web App (PWA)** for vertical short-form video creation, gameplay & podcast clipping, AI script writing, and code-animated motion reels.

## Quick Start on Any New PC (Just Repo + `.env.local`)

1. **Clone the repository:**
   ```powershell
   git clone https://github.com/prathammalkan/CLIPPING-LAADLE.git
   cd CLIPPING-LAADLE
   ```
2. **Place your `.env.local` in the project root** (copy from [`.env.example`](.env.example)):
   ```powershell
   Copy-Item .env.example .env.local
   # Add your free GEMINI_API_KEY and/or GROQ_API_KEY inside .env.local
   ```
3. **Install & Launch Everything in One Command:**
   - **Windows (PowerShell):**
     ```powershell
     .\start.ps1
     ```
     *(First run automatically invokes `.\setup.ps1` to install Python/Node/FFmpeg/Deno if missing via `winget`, creates `backend\.venv`, installs Python & Node packages, ensures headless Chromium, builds the production PWA, and starts all 3 services.)*
   - **macOS / Linux:**
     ```bash
     chmod +x setup.sh start.sh stop.sh
     ./start.sh
     ```
4. Open **http://localhost:5173** and install ClipForge as a native desktop/mobile PWA.

---

## Use the PWA on Another PC, Phone, or Tablet

Choose whichever mode fits your setup:

1. **Run directly on another PC (standalone):**
   Clone the repo, drop your `.env.local` in the project directory, and run `.\start.ps1` (or `./start.sh`).
2. **Use from your phone, tablet, or second device over HTTPS (`-Share`):**
   ```powershell
   .\start.ps1 -Share
   ```
   Starts a single-origin Cloudflare HTTPS tunnel (`https://*.trycloudflare.com`) proxying both the PWA UI and backend APIs — open that URL on any device and tap **Install App** (with full Web Share Target support for sharing YouTube links directly into ClipForge).
3. **Same-Wi-Fi LAN mode (`-Lan`):**
   ```powershell
   .\start.ps1 -Lan
   ```
4. **Docker Compose (optional):**
   ```bash
   docker compose --env-file .env.local up --build
   ```
5. **Hybrid Vercel Frontend + Local PC Backend:**
   Deploy `frontend/` to Vercel, then open **Settings → Cross-Device PWA** and enter your PC's tunnel/Tailscale URL.

---

## Core Studios

- **Gameplay & Viral Clipper (`#clipper`):** YouTube / Twitch / Kick / MP4 ingest with Deno EJS, YouTube **Most-Replayed heatmap** mining, **Groq Cloud Whisper (`whisper-large-v3-turbo`, 216×)** + local `faster-whisper` fallback, Deep mode 2-pass AI viral hook selection, 5 layouts (`Timely Creation Facecam + 3:4 Gameplay`, `Split`, `Blur`, `AI Face Tracking`, `Center Crop`), 12 zero-jitter ASS karaoke caption presets (Hinglish, English, Hindi), hook banners, procedural SFX (`-14 LUFS`), Safe-Zone QA overlay, YouTube SEO & 1280×720 thumbnail maker, and direct OAuth2 **YouTube Shorts** publishing.
- **Motion Studio & AI Script Writer (`#motion`):** AI scene breakdown writer + dual-engine 1080×1920 animation studio (**HyperFrames + GSAP** & **Lemo-Core Canvas2D**), **406 Motion Cards**, live interactive timeline scrubbing, automated scene artwork, Edge-TTS neural voices (Hindi/Hinglish/English) + optional offline **Kokoro ONNX**, and direct YouTube Shorts publishing.
- **Settings & Diagnostics (`#settings`):** Multi-key `$0-bill` Gemini & Groq quota monitor (85% auto-swap, 95% pause guard), live `.env / .env.local` hot-reload, YouTube OAuth setup, and full system self-check.

## Useful Commands

```powershell
.\setup.ps1                    # Install core tools, venv, npm deps & build PWA
.\setup.ps1 -WithKokoro        # Also download offline Kokoro ONNX voice weights
.\setup.ps1 -WithDemucs        # Also install optional Demucs vocal isolation (~2.5 GB)
.\start.ps1 -Production        # Build & serve production PWA bundle with Service Worker
.\start.ps1 -Share             # Production PWA + instant HTTPS tunnel for mobile/other PCs
.\stop.ps1                     # Stop all services cleanly
```
