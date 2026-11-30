#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

echo "======================================================="
echo "  Timely Creation - Zero-Friction Setup (macOS/Linux)  "
echo "======================================================="

install_hint() {
  if command -v brew >/dev/null 2>&1; then
    echo "brew install $1"
  elif command -v apt-get >/dev/null 2>&1; then
    echo "sudo apt-get update && sudo apt-get install -y $2"
  elif command -v dnf >/dev/null 2>&1; then
    echo "sudo dnf install -y $2"
  elif command -v pacman >/dev/null 2>&1; then
    echo "sudo pacman -S --noconfirm $2"
  else
    echo "install $1 via your system package manager"
  fi
}

echo "[1/4] Checking system tools..."
if ! command -v python3 >/dev/null 2>&1; then
  echo "  [MISSING] python3 not found. Run: $(install_hint python@3.12 'python3 python3-venv python3-pip')"
  exit 1
fi
echo "  [OK] python3 ($(python3 --version))"

if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    echo "  [INSTALL] Installing ffmpeg via Homebrew..."
    brew install ffmpeg
  elif command -v apt-get >/dev/null 2>&1 && [[ "${EUID:-$(id -u)}" -eq 0 || -x "$(command -v sudo || true)" ]]; then
    echo "  [INSTALL] Installing ffmpeg via apt..."
    sudo apt-get update && sudo apt-get install -y ffmpeg
  else
    echo "  [MISSING] ffmpeg/ffprobe not found. Run: $(install_hint ffmpeg ffmpeg)"
    exit 1
  fi
fi
echo "  [OK] ffmpeg ($(command -v ffmpeg))"

if ! command -v deno >/dev/null 2>&1; then
  echo "  [INSTALL] Installing Deno JS runtime for yt-dlp..."
  curl -fsSL https://deno.land/install.sh | sh
  export PATH="$HOME/.deno/bin:$PATH"
fi
echo "  [OK] deno ($(command -v deno || echo 'installed in ~/.deno/bin'))"

echo "[2/4] Setting up Python virtual environment (.venv)..."
VENV_DIR="$ROOT/.venv"
if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  python3 -m venv "$VENV_DIR"
fi

if command -v uv >/dev/null 2>&1; then
  uv pip install --python "$VENV_DIR/bin/python" -r "$ROOT/requirements.txt"
  uv pip install --python "$VENV_DIR/bin/python" -U "yt-dlp[default]"
else
  "$VENV_DIR/bin/pip" install --upgrade pip
  "$VENV_DIR/bin/pip" install -r "$ROOT/requirements.txt"
  "$VENV_DIR/bin/pip" install -U "yt-dlp[default]"
fi

echo "[3/4] Checking environment config (.env.local / .env)..."
if [[ ! -f "$ROOT/.env.local" && ! -f "$ROOT/env.local" && ! -f "$ROOT/.env" ]]; then
  cp "$ROOT/.env.example" "$ROOT/.env.local"
  echo "  [CREATED] .env.local from .env.example — customize if needed."
else
  echo "  [OK] Environment file detected."
fi

echo "[4/4] Running pre-flight verification..."
"$VENV_DIR/bin/python" "$ROOT/verify_pipeline.py"

echo ""
echo "Setup complete! Run the pipeline anytime with:"
echo '  ./run_pipeline.sh --url "https://youtu.be/VIDEO_ID"'
