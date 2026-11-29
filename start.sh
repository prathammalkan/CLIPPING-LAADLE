#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

PRODUCTION=0
LAN=0
SHARE=0
PORT="${PORT:-5173}"

for arg in "$@"; do
  case "$arg" in
    --production) PRODUCTION=1 ;;
    --lan) LAN=1 ;;
    --share) SHARE=1; PRODUCTION=1 ;;
  esac
done

PY_EXE="$ROOT/backend/.venv/bin/python"
if [[ ! -x "$PY_EXE" || ! -d "$ROOT/frontend/node_modules" || ! -d "$ROOT/motion/node_modules" ]]; then
  echo "First-run setup detected — running setup.sh..."
  bash "$ROOT/setup.sh"
fi

export DATA_DIR="$ROOT/data"
export MOTION_URL="http://127.0.0.1:3000"
export LEMO_OPUSCAR_HOME="${LEMO_OPUSCAR_HOME:-$HOME/lemo-opuscar}"

LOG_DIR="$ROOT/data/logs"
mkdir -p "$LOG_DIR"

bash "$ROOT/stop.sh" >/dev/null 2>&1 || true

if [[ "$PRODUCTION" -eq 1 ]]; then
  (cd "$ROOT/frontend" && npm run build)
fi

echo "Starting ClipForge Motion Service (:3000)..."
(cd "$ROOT/motion" && nohup node server.js >"$LOG_DIR/motion.out.log" 2>"$LOG_DIR/motion.err.log" & echo $! >"$LOG_DIR/motion.pid")

BACK_HOST="127.0.0.1"
FRONT_HOST="127.0.0.1"
if [[ "$LAN" -eq 1 ]]; then
  BACK_HOST="0.0.0.0"
  FRONT_HOST="0.0.0.0"
fi

echo "Starting ClipForge Backend API (:8000)..."
(cd "$ROOT/backend" && nohup "$PY_EXE" -m uvicorn app.main:app --host "$BACK_HOST" --port 8000 >"$LOG_DIR/backend.out.log" 2>"$LOG_DIR/backend.err.log" & echo $! >"$LOG_DIR/backend.pid")

FRONT_MODE="dev"
[[ "$PRODUCTION" -eq 1 ]] && FRONT_MODE="preview"
echo "Starting ClipForge PWA Frontend (:$PORT)..."
(cd "$ROOT/frontend" && nohup npm run "$FRONT_MODE" -- --host "$FRONT_HOST" --port "$PORT" --strictPort >"$LOG_DIR/frontend.out.log" 2>"$LOG_DIR/frontend.err.log" & echo $! >"$LOG_DIR/frontend.pid")

cleanup_on_err() {
  local rc=$?
  if [[ "$rc" -ne 0 ]]; then
    bash "$ROOT/stop.sh" >/dev/null 2>&1 || true
  fi
}
trap cleanup_on_err EXIT

wait_url() {
  local url="$1"
  for _ in $(seq 1 25); do
    if curl -fsS "$url" >/dev/null 2>&1; then return 0; fi
    sleep 0.6
  done
  return 1
}

wait_url "http://127.0.0.1:3000/health"
wait_url "http://127.0.0.1:8000/api/health"
wait_url "http://127.0.0.1:$PORT/"

TUNNEL_URL=""
if [[ "$SHARE" -eq 1 ]] && command -v cloudflared >/dev/null 2>&1; then
  rm -f "$LOG_DIR/tunnel.out.log" "$LOG_DIR/tunnel.err.log"
  nohup cloudflared tunnel --no-autoupdate --url "http://127.0.0.1:$PORT" >"$LOG_DIR/tunnel.out.log" 2>"$LOG_DIR/tunnel.err.log" &
  echo $! >"$LOG_DIR/tunnel.pid"
  for _ in $(seq 1 25); do
    sleep 0.6
    TUNNEL_URL=$(grep -Eo 'https://[a-zA-Z0-9-]+\.trycloudflare\.com' "$LOG_DIR/tunnel.err.log" "$LOG_DIR/tunnel.out.log" 2>/dev/null | head -n1 || true)
    [[ -n "$TUNNEL_URL" ]] && break
  done
fi

trap - EXIT
echo ""
echo "ClipForge Studio is LIVE!"
echo "  Local PWA URL: http://localhost:$PORT"
[[ -n "$TUNNEL_URL" ]] && echo "  Cross-Device HTTPS PWA: $TUNNEL_URL"
echo "  Backend Docs:  http://127.0.0.1:8000/docs"
echo "  Stop all:      ./stop.sh"
