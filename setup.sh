#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

WITH_DEMUCS=0
WITH_KOKORO=0
SKIP_BROWSER=0

for arg in "$@"; do
  case "$arg" in
    --with-demucs) WITH_DEMUCS=1 ;;
    --with-kokoro) WITH_KOKORO=1 ;;
    --skip-browser) SKIP_BROWSER=1 ;;
  esac
done

echo "================================================="
echo "  ClipForge Studio - Zero-Friction Setup (Unix)  "
echo "================================================="

need_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "  [MISSING] $1 not found. $2"
    return 1
  fi
  echo "  [OK] $1 found ($(command -v "$1"))"
}

echo "[1/5] Checking system tools..."
if ! command -v python3 >/dev/null 2>&1; then
  echo "Install Python 3.11+ first (e.g. brew install python@3.12 or apt install python3 python3-venv)"
  exit 1
fi
need_cmd node "Install Node.js 20+ LTS (https://nodejs.org)"
need_cmd ffmpeg "Install FFmpeg (brew install ffmpeg or apt install ffmpeg)"
if ! command -v deno >/dev/null 2>&1; then
  echo "  [INSTALL] Installing Deno JS runtime for yt-dlp..."
  curl -fsSL https://deno.land/install.sh | sh
  export PATH="$HOME/.deno/bin:$PATH"
fi
echo "  [OK] deno found"

mkdir -p data/{jobs,motion,neon_jobs,voice_previews,captions_lab,audio_clean,logs,models/kokoro}

echo "[2/5] Setting up Python virtual environment..."
VENV_DIR="$ROOT/backend/.venv"
if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  python3 -m venv "$VENV_DIR"
fi
if command -v uv >/dev/null 2>&1; then
  uv pip install --python "$VENV_DIR/bin/python" -r backend/requirements.txt
  uv pip install --python "$VENV_DIR/bin/python" -U "yt-dlp[default]"
  [[ "$WITH_DEMUCS" -eq 1 ]] && uv pip install --python "$VENV_DIR/bin/python" -r backend/requirements-optional.txt
else
  "$VENV_DIR/bin/pip" install --upgrade pip
  "$VENV_DIR/bin/pip" install -r backend/requirements.txt
  "$VENV_DIR/bin/pip" install -U "yt-dlp[default]"
  [[ "$WITH_DEMUCS" -eq 1 ]] && "$VENV_DIR/bin/pip" install -r backend/requirements-optional.txt
fi

echo "[3/5] Installing Motion Engine dependencies..."
(
  cd "$ROOT/motion"
  npm install --no-audit --no-fund
  if [[ "$SKIP_BROWSER" -eq 0 ]]; then
    npx --no-install hyperframes browser ensure || true
    npx --no-install playwright-core install chromium-headless-shell || true
  fi
)

echo "[4/5] Installing & building PWA Frontend..."
(
  cd "$ROOT/frontend"
  npm install --no-audit --no-fund
  npm run build
)

if [[ "$WITH_KOKORO" -eq 1 ]]; then
  echo "[Optional] Downloading Kokoro ONNX models..."
  mkdir -p "$ROOT/data/models/kokoro"
  [[ -f "$ROOT/data/models/kokoro/kokoro-v1.0.onnx" ]] || curl -L "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx" -o "$ROOT/data/models/kokoro/kokoro-v1.0.onnx"
  [[ -f "$ROOT/data/models/kokoro/voices-v1.0.bin" ]] || curl -L "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin" -o "$ROOT/data/models/kokoro/voices-v1.0.bin"
fi

echo "[5/5] Checking environment file..."
if [[ ! -f "$ROOT/.env.local" && ! -f "$ROOT/env.local" && ! -f "$ROOT/.env" ]]; then
  cp "$ROOT/.env.example" "$ROOT/.env.local"
  echo "  [CREATED] .env.local from .env.example — paste your API keys in .env.local or Settings UI."
else
  echo "  [OK] Environment file detected."
fi

echo ""
echo "Setup complete! Run:"
echo "  ./start.sh           # Local desktop PWA (http://localhost:5173)"
echo "  ./start.sh --share   # Public HTTPS PWA link for mobile / other PCs"
