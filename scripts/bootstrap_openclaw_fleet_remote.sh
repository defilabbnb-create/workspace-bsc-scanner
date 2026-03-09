#!/bin/bash
set -euo pipefail

ROOT_DIR="${OPENCLAW_FLEET_ROOT:-$HOME/openclaw-fleet}"
API_HOST="${OPENCLAW_FLEET_HOST:-127.0.0.1}"
API_PORT="${OPENCLAW_FLEET_PORT:-8765}"
CONSOLE_PORT="${OPENCLAW_FLEET_STREAMLIT_PORT:-8510}"
REFRESH="${OPENCLAW_FLEET_REFRESH:-20}"

mkdir -p "$ROOT_DIR/bin" "$ROOT_DIR/logs"

cat > "$ROOT_DIR/bin/run_fleet_api.sh" <<EOF
#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner
export OPENCLAW_FLEET_HOST="$API_HOST"
export OPENCLAW_FLEET_PORT="$API_PORT"
exec bash scripts/run_openclaw_fleet_api.sh
EOF
chmod +x "$ROOT_DIR/bin/run_fleet_api.sh"

cat > "$ROOT_DIR/bin/run_fleet_console.sh" <<EOF
#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner
export OPENCLAW_FLEET_API="http://$API_HOST:$API_PORT"
export OPENCLAW_FLEET_STREAMLIT_PORT="$CONSOLE_PORT"
export OPENCLAW_FLEET_REFRESH="$REFRESH"
exec bash scripts/run_openclaw_fleet_console.sh
EOF
chmod +x "$ROOT_DIR/bin/run_fleet_console.sh"

cat > "$ROOT_DIR/README.txt" <<EOF
OpenClaw Fleet remote bootstrap generated.

API:
  $ROOT_DIR/bin/run_fleet_api.sh

Console:
  $ROOT_DIR/bin/run_fleet_console.sh

Logs directory:
  $ROOT_DIR/logs
EOF

echo "REMOTE_BOOTSTRAP_READY root=$ROOT_DIR api=$API_HOST:$API_PORT console=$CONSOLE_PORT"
