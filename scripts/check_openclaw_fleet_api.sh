#!/bin/bash
set -euo pipefail
URL="${1:-http://127.0.0.1:8765/api/fleet/summary}"
python3 - "$URL" <<'PY'
import json
import sys
import urllib.request

url = sys.argv[1]
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
with opener.open(url, timeout=8) as resp:
    payload = json.loads(resp.read().decode())
print(json.dumps(payload, ensure_ascii=False, indent=2))
PY
