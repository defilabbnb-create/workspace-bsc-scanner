#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose ps
for f in \
  projects/demo-project/01_sheji/login-flow.md \
  projects/demo-project/06_jueding/task-001-plan.md \
  projects/demo-project/02_houduan/login_api.py \
  projects/demo-project/02_houduan/task-001-report.md \
  projects/demo-project/03_qianduan/login_page.html \
  projects/demo-project/03_qianduan/task-001-report.md \
  projects/demo-project/04_ceshi/task-001-test-report.md; do
  if [ -f "$f" ]; then
    echo "[PASS] $f"
  else
    echo "[FAIL] missing $f"
    exit 1
  fi
done

grep -q "/api/login" projects/demo-project/03_qianduan/login_page.html
grep -q "admin" projects/demo-project/02_houduan/login_api.py
grep -q "PASS" projects/demo-project/04_ceshi/task-001-test-report.md

echo "[acceptance] demo-project minimum loop PASS"
