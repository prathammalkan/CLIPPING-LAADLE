# 🚀 Timely Creation: Complete Viral 9:16 Shorts Pipeline Guide

This document describes how to set up, operate, and transfer the **Automated Viral 9:16 Shorts Generation Pipeline** across devices.

---

## 1. Pipeline Architecture & Core Rules

The pipeline enforces 4 strict engineering rules to generate viral-ready YouTube Shorts / Instagram Reels / TikToks from any long-form video:

### **Rule A: Zero Audio-Video Drift (Guaranteed Sync)**
* YouTube DASH streams downloaded in sections often have misaligned internal timestamps that cause audio-video desync in standard ffmpeg cuts.
* The pipeline enforces PTS normalization:
  * Video: `-vf "trim=start=0:duration={dur},setpts=PTS-STARTPTS"`
  * Audio: `-af "atrim=start=0:duration={dur},asetpts=PTS-STARTPTS,aresample=async=1:first_pts=0"`
* Every rendered file is programmatically verified using `ffprobe` to ensure `Video PTS == 0.000000` and `Audio PTS == 0.000000`.

### **Rule B: Viral Framing Formula (1080x1920 9:16)**
```
+---------------------------------------------------+
|  ZONE 1: TOP FACECAM (y: 0 - 400)                 |
|  - Cropped Creator Camera scaled to 620x400       |
|  - Horizontally Centered at x=230                 |
+---------------------------------------------------+
|  ZONE 2: CENTER ACTIVE GAMEPLAY (y: 400 - 1840)   |
|  - 3:4 Aspect Ratio (1080x1440)                   |
|  - Centered on character/vehicle action           |
|  - Zero black bars (fills width completely)       |
+---------------------------------------------------+
|  ZONE 3: AMBIENT BACKGROUND                       |
|  - Full canvas (1080x1920) blurred background     |
|  - Boxblur: 25:2 + Darkened tint (brightness=-0.15)|
+---------------------------------------------------+
```

### **Rule C: Word-by-Word Hormozi Karaoke Subtitles**
* **Font**: Impact or Montserrat ExtraBold, 72pt.
* **Colors**: Pure White (`#FFFFFF`) with 8px heavy black outline (`#000000`).
* **Active Word Pop**: Dynamic pop in Electric Yellow (`#00E5FF` / `\1c&H00E5FF&`) with scale pop (`\fscx115\fscy115`).
* **Position**: Centered at `\pos(540, 825)` — comfortably in the upper third of gameplay, clear of bottom UI badges.
* **Transliteration**: Clean uppercase Hinglish with punctuation & Devanagari dandas (`।`) stripped.

### **Rule D: Clean Workspace**
* Deliverable folders (e.g. `Techno Gamerz/`) contain **strictly final `.mp4` video files**.
* All temporary slices, subtitles (`.ass`), and partial downloads are stored in temporary scratch directories and cleaned automatically.

---

## 2. System Requirements on a New Device

To run this pipeline on another computer, ensure the following are installed:

1. **Operating System**: Windows 10/11, macOS, or Linux.
2. **Python**: Python 3.10 or higher.
3. **FFmpeg & FFprobe**:
   * Must be installed and accessible in the system PATH.
   * *Windows install via winget*: `winget install Gyan.FFmpeg`
   * *Ubuntu/Debian*: `sudo apt install ffmpeg`
   * *macOS*: `brew install ffmpeg`
4. **Hardware Acceleration (Recommended)**:
   * NVIDIA GPU with NVENC support (GeForce GTX 10-series or newer, RTX series).
   * *Note*: If no NVIDIA GPU is detected, the pipeline automatically falls back to CPU encoding (`libx264`).

---

## 3. How to Transfer the Pipeline to Another Device

### **Step 1: Copy the Project Directory**
Copy the `TIMELY CREATION/` folder to the target device using a USB drive, cloud storage, or local network.

Your project root should look like this:
```
TIMELY CREATION/
├── pipeline/
│   ├── __init__.py
│   ├── pipeline_engine.py       # Master end-to-end generator
│   └── roman.py                 # Self-contained Hinglish transliteration engine
├── PIPELINE_GUIDE.md            # This manual
├── requirements.txt             # Python dependencies
├── verify_pipeline.py           # Pre-flight system check
├── run_pipeline.bat             # Windows 1-click batch launcher
└── run_pipeline.ps1             # PowerShell script launcher
```

### **Step 2: Install Python Dependencies**
Open a terminal in the project root and install the dependencies:
```bash
pip install -r requirements.txt
```

### **Step 3: Run the Pre-flight Check**
Run the diagnostic script to verify FFmpeg, Python, and the transliteration engine:
```bash
python verify_pipeline.py
```
If all checks pass, you are ready to generate clips!

---

## 4. Usage & Command Reference

### **Basic Command (Automatic Everything)**
```bash
python pipeline/pipeline_engine.py --url "https://youtu.be/VIDEO_ID"
```
* Automatically fetches video title and creator name.
* Automatically downloads captions.
* Automatically slices the timeline into ~60s parts snapped to sentences.
* Automatically renders with zero drift and stores them in `<project_root>/<Creator_Name>/`.

---

### **Full Production Command (Skipping Intro/Outro)**
To reproduce the exact process used for long gameplay streams:
```bash
python pipeline/pipeline_engine.py ^
  --url "https://youtu.be/169ZzvPxvvM" ^
  --creator "Techno Gamerz" ^
  --skip-intro 841.5 ^
  --skip-outro 7356.0 ^
  --part-duration 60.0 ^
  --device auto
```

#### Parameter Breakdown:
| Flag | Description | Default |
| :--- | :--- | :--- |
| `--url` | YouTube video URL (DASH section download) | **Required** |
| `--creator` | Creator or channel name for destination folder | Extracted from YT |
| `--skip-intro` | Start timestamp in seconds (skips intro/cutscenes) | `0.0` |
| `--skip-outro` | End timestamp in seconds (skips outro/sign-off) | End of video |
| `--part-duration` | Target duration in seconds per Short | `60.0` |
| `--device` | Encoding device: `auto`, `cuda` (NVENC), or `cpu` | `auto` |
| `--output-dir` | Custom destination directory | `<root>/<creator>` |

---

## 5. Resuming Interrupted Batches (Idempotency)

The pipeline is built with automatic idempotency:
* If a download or system restart interrupts processing, simply run the command again.
* The script inspects the output folder: any part that already exists, is $>1\text{ MB}$, and has verified `PTS 0.000000` is **automatically skipped**.
* Processing immediately resumes from the first unfinished episode.

---

## 6. Troubleshooting

* **YouTube 403 Forbidden Throttling**:
  * The script includes an automated 5-attempt retry loop with exponential backoff (`3s, 6s, 9s...`) and `--retries 10`.
* **Corrupt Temporary Files**:
  * If a network drop leaves a zero-byte or corrupt slice, delete any `.part` files in `pipeline_temp/` and re-run.
* **Webcam Crop Adjustment**:
  * The default facecam crop is tuned for top-right creator cameras: `(1534, 115, 361, 220)` on 1920x1070 reference.
  * For creators with top-left cameras, edit `cam_crop_preset` in `pipeline_engine.py`.
