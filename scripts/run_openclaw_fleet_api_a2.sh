#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner

export OPENCLAW_FLEET_MACHINE_ID="a2-test"
export OPENCLAW_FLEET_MACHINE_NAME="A2 Test Machine"
export OPENCLAW_FLEET_MACHINE_ROLE="test"
export OPENCLAW_FLEET_MACHINE_OWNER="local"
export OPENCLAW_FLEET_MACHINE_TAGS="a2,test,sandbox,simulated,shared-host"
export OPENCLAW_FLEET_GATEWAY_URL="ws://127.0.0.1:38789"
export OPENCLAW_FLEET_DASHBOARD_URL="http://127.0.0.1:38789/"
export OPENCLAW_FLEET_PROVIDER_BASE_URL="http://127.0.0.1:38765"
export OPENCLAW_FLEET_PROVIDER_MODEL="qwen3.5-122b-a10b-mlx-finetuned"
export OPENCLAW_FLEET_CONTEXT_WINDOW="16384"
export OPENCLAW_FLEET_MAX_TOKENS="4096"
export OPENCLAW_FLEET_PORT="38765"
export OPENCLAW_FLEET_SERVER="uvicorn"

exec bash scripts/run_openclaw_fleet_api.sh
