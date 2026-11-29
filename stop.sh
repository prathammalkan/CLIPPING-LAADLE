#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$ROOT/data/logs"

for name in tunnel motion backend frontend; do
  if [[ -f "$LOG_DIR/${name}.pid" ]]; then
    pid="$(cat "$LOG_DIR/${name}.pid" || true)"
    if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
      if command -v pkill >/dev/null 2>&1; then pkill -P "$pid" 2>/dev/null || true; fi
      kill "$pid" 2>/dev/null || true
    fi
    rm -f "$LOG_DIR/${name}.pid"
  fi
done
echo "Stopped ClipForge services cleanly."
