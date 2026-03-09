#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner
HOST="${OPENCLAW_FLEET_HOST:-127.0.0.1}"
PORT="${OPENCLAW_FLEET_PORT:-8765}"
PYTHON_BIN="${OPENCLAW_FLEET_PYTHON:-python3}"
exec "$PYTHON_BIN" -m src.openclaw_fleet_api --host "$HOST" --port "$PORT"
