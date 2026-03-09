#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p \
  "$ROOT/state/chanpin" \
  "$ROOT/state/sheji" \
  "$ROOT/state/houduan" \
  "$ROOT/state/qianduan" \
  "$ROOT/state/ceshi"

ROOT="$ROOT" python3 - <<'PY'
import json, pathlib, secrets, os
root = pathlib.Path(os.environ["ROOT"]) / "config"
roles = [
    ("chanpin", 18801),
    ("sheji", 18802),
    ("houduan", 18803),
    ("qianduan", 18804),
    ("ceshi", 18805),
]
for role, port in roles:
    path = root / role / "openclaw.json"
    data = json.loads(path.read_text())
    token = secrets.token_hex(24)
    data["gateway"]["port"] = port
    data["gateway"]["auth"]["token"] = token
    data["gateway"]["remote"]["token"] = token
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(f"{role}: {token}")
PY

echo "[init] done"
