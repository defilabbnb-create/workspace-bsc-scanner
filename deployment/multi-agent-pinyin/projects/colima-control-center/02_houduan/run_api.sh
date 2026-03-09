#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

python3 -m uvicorn control_api:app --host 127.0.0.1 --port 8787 --reload
