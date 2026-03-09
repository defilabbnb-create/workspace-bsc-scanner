#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner
API_BASE="${OPENCLAW_FLEET_API:-http://127.0.0.1:8765}"
PORT="${OPENCLAW_FLEET_STREAMLIT_PORT:-8510}"
STREAMLIT_BIN="${OPENCLAW_FLEET_STREAMLIT_BIN:-./venv/bin/streamlit}"
if [ ! -x "$STREAMLIT_BIN" ]; then
  STREAMLIT_BIN="streamlit"
fi
export OPENCLAW_FLEET_API="$API_BASE"
exec "$STREAMLIT_BIN" run src/openclaw_fleet_console.py --server.port "$PORT" --server.address 127.0.0.1
