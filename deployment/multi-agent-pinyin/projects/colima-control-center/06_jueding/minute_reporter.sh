#!/usr/bin/env bash
set -euo pipefail

ROOT="/Users/v188/workspace-bsc-scanner/deployment/multi-agent-pinyin/projects/colima-control-center"
OUT="$ROOT/07_shigu/minute-progress.log"
SUMMARY="$ROOT/06_jueding/progress_summary.py"
WATCHDOG="$ROOT/07_shigu/watchdog_report.md"

mkdir -p "$(dirname "$OUT")"

while true; do
  python3 "$SUMMARY"
  {
    echo "=== $(date '+%Y-%m-%d %H:%M:%S') ==="
    if [ -f "$WATCHDOG" ]; then
      sed -n '1,120p' "$WATCHDOG"
    else
      echo "watchdog report missing"
    fi
    echo
  } >> "$OUT"
  sleep 60
done
