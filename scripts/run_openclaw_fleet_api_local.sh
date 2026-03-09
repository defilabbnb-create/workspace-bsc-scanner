#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner

export OPENCLAW_FLEET_MACHINE_ID="local-main"
export OPENCLAW_FLEET_MACHINE_NAME="Local Main"
export OPENCLAW_FLEET_MACHINE_ROLE="host"
export OPENCLAW_FLEET_MACHINE_OWNER="local"
export OPENCLAW_FLEET_MACHINE_TAGS="openclaw,local"
export OPENCLAW_FLEET_GATEWAY_URL="ws://127.0.0.1:18789"
export OPENCLAW_FLEET_DASHBOARD_URL="http://127.0.0.1:18789/"
export OPENCLAW_FLEET_PROVIDER_BASE_URL="http://127.0.0.1:8765"
export OPENCLAW_FLEET_PROVIDER_MODEL="default"
export OPENCLAW_FLEET_CONTEXT_WINDOW="200000"
export OPENCLAW_FLEET_MAX_TOKENS="4096"
export OPENCLAW_FLEET_PORT="8765"
export OPENCLAW_FLEET_SERVER="uvicorn"

exec bash scripts/run_openclaw_fleet_api.sh
