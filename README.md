# Timely Creation — Automated Viral 9:16 Shorts Pipeline

Portable, end-to-end **9:16 vertical Shorts generator** built for gameplay & creator long-form videos:
- **Zero A/V Drift (`setpts` / `asetpts` + `ffprobe` PTS `0.000000` verification)**
- **Viral 3-Zone 1080×1920 Layout**: centered `620×400` top facecam (`y: 0–400`), `1080×1440` `3:4` active gameplay (`y: 400–1840`), and darkened blurred `1080×1920` ambient backdrop
- **Word-by-Word Hormozi Karaoke ASS Subtitles**: Caption Engine v2.0 (`roman.py` + `hinglish_lexicon.py`) with uppercase Hinglish transliteration and `#00E5FF` active word pop
- **Hardware-Accelerated NVENC** with automatic CPU `libx264` fallback and idempotent resume

---

## Quick Start on Any New PC or Device (Repo + `.env.local`)

1. **Clone the `timely-creation` branch:**
   ```powershell
   git clone -b timely-creation https://github.com/prathammalkan/CLIPPING-LAADLE.git timely-creation
   cd timely-creation
   ```

2. **Place your `.env.local` in the project root** *(optional — or copy from [`.env.example`](.env.example))*
   ```powershell
   Copy-Item .env.example .env.local
   ```
   `pipeline/pipeline_engine.py` automatically loads `.env`, `env.local`, and `.env.local` from the project root (`.env.local` is gitignored).

3. **One-Command Install & Run:**
   - **Windows (PowerShell):**
     ```powershell
     .\setup.ps1
     .\run_pipeline.ps1 -Url "https://youtu.be/VIDEO_ID"
     ```
     *(Or just run `.\run_pipeline.ps1 -Url "..."` — first run automatically runs `setup.ps1`, installs Python 3.12 / FFmpeg / Deno via `winget` if missing, creates `.venv`, installs `requirements.txt`, and runs `verify_pipeline.py`.)*

   - **macOS / Linux:**
     ```bash
     chmod +x setup.sh run_pipeline.sh
     ./setup.sh
     ./run_pipeline.sh --url "https://youtu.be/VIDEO_ID"
     ```

---

## Production Example

```powershell
.\run_pipeline.ps1 `
  -Url "https://youtu.be/169ZzvPxvvM" `
  -Creator "Techno Gamerz" `
  -SkipIntro 841.5 `
  -SkipOutro 7356.0 `
  -PartDuration 60.0 `
  -Device auto
```

See [`PIPELINE_GUIDE.md`](PIPELINE_GUIDE.md) for the full architecture and parameter reference.
