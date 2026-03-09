#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner
HOST="${OPENCLAW_FLEET_HOST:-127.0.0.1}"
PORT="${OPENCLAW_FLEET_PORT:-8765}"
SERVER="${OPENCLAW_FLEET_SERVER:-auto}"

pick_python() {
  local candidates=()
  if [ -n "${OPENCLAW_FLEET_PYTHON:-}" ]; then
    candidates+=("$OPENCLAW_FLEET_PYTHON")
  fi
  candidates+=("./venv/bin/python" "python3" "python")

  for py in "${candidates[@]}"; do
    if [ ! -x "$py" ] && ! command -v "$py" >/dev/null 2>&1; then
      continue
    fi
    if "$py" - <<'PY' >/dev/null 2>&1
import flask, requests
print('ok')
PY
    then
      echo "$py"
      return 0
    fi
  done
  return 1
}

PYTHON_BIN="$(pick_python)" || {
  echo "FLEET_API_RUNTIME_MISSING: need python with flask+requests" >&2
  exit 1
}

echo "[fleet-api] using python: $PYTHON_BIN server=$SERVER machine=${OPENCLAW_FLEET_MACHINE_ID:-local-main} port=$PORT"
exec "$PYTHON_BIN" -m src.openclaw_fleet_api --host "$HOST" --port "$PORT" --server "$SERVER"
