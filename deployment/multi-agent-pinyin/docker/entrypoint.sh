#!/usr/bin/env bash
set -euo pipefail

STATE_DIR="${OPENCLAW_STATE_DIR:-/state}"
CONFIG_PATH="${OPENCLAW_CONFIG_PATH:-/root/.openclaw/openclaw.json}"
PROMPT_PATH="${ROLE_PROMPT_PATH:-}"
ROLE_NAME="${ROLE_NAME:-worker}"
PORT="${OPENCLAW_PORT:-18801}"
TOKEN="${OPENCLAW_GATEWAY_TOKEN:-dev-token}"

mkdir -p "${STATE_DIR}" /root/.openclaw /workspace/prompts /workspace/projects
export OPENCLAW_STATE_DIR="${STATE_DIR}"
export OPENCLAW_CONFIG_PATH="${CONFIG_PATH}"

if [ ! -f "${CONFIG_PATH}" ]; then
  echo "[entrypoint] missing config: ${CONFIG_PATH}" >&2
  exit 1
fi

if [ -n "${PROMPT_PATH}" ] && [ -f "${PROMPT_PATH}" ]; then
  echo "[entrypoint] role=${ROLE_NAME} prompt=${PROMPT_PATH}"
else
  echo "[entrypoint] role=${ROLE_NAME} prompt=NONE"
fi

echo "[entrypoint] state=${STATE_DIR} port=${PORT}"
exec openclaw gateway run --allow-unconfigured --port "${PORT}" --bind loopback --auth token --token "${TOKEN}"
