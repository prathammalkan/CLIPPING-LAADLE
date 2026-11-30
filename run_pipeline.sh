#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

VENV_PY="$ROOT/.venv/bin/python"
if [[ ! -x "$VENV_PY" ]]; then
  echo "[SETUP] First run detected — running setup.sh..."
  chmod +x "$ROOT/setup.sh"
  "$ROOT/setup.sh"
fi

if [[ $# -eq 0 ]]; then
  echo "Environment ready! Usage:"
  echo '  ./run_pipeline.sh --url "https://youtu.be/VIDEO_ID"'
  exit 0
fi

exec "$VENV_PY" "$ROOT/pipeline/pipeline_engine.py" "$@"
