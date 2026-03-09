#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner
API_BASE="${OPENCLAW_FLEET_API:-http://127.0.0.1:8765}"
PORT="${OPENCLAW_FLEET_STREAMLIT_PORT:-8510}"

pick_streamlit() {
  local candidates=()
  if [ -n "${OPENCLAW_FLEET_STREAMLIT_BIN:-}" ]; then
    candidates+=("$OPENCLAW_FLEET_STREAMLIT_BIN")
  fi
  candidates+=("./venv/bin/streamlit" "streamlit")

  for bin in "${candidates[@]}"; do
    if [ -x "$bin" ] || command -v "$bin" >/dev/null 2>&1; then
      echo "$bin"
      return 0
    fi
  done
  return 1
}

STREAMLIT_BIN="$(pick_streamlit)" || {
  echo "FLEET_CONSOLE_RUNTIME_MISSING: need streamlit" >&2
  exit 1
}

export OPENCLAW_FLEET_API="$API_BASE"
echo "[fleet-console] using streamlit: $STREAMLIT_BIN"
exec "$STREAMLIT_BIN" run src/openclaw_fleet_console.py --server.port "$PORT" --server.address 127.0.0.1
