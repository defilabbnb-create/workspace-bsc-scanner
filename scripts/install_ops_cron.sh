#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="$ROOT/runtime/cron"
OUT_FILE="$OUT_DIR/project_ops.crontab"
PYTHON="$(command -v python3)"

mkdir -p "$OUT_DIR"

cat > "$OUT_FILE" <<EOF
# OpenClaw BSC Scanner ops cron template
# Install manually with: crontab $OUT_FILE
# Generated at: $(date '+%Y-%m-%d %H:%M:%S')

# Every 30 minutes: safe ops check
*/30 * * * * cd $ROOT && $PYTHON scripts/project_ops_check.py >> runtime/cron/project_ops_check.log 2>&1

# Daily 03:15: optional maintenance (backup + PoA smoke)
15 3 * * * cd $ROOT && $PYTHON scripts/project_ops_check.py --with-optional >> runtime/cron/project_ops_nightly.log 2>&1
EOF

echo "$OUT_FILE"
echo "Review it, then install manually with: crontab $OUT_FILE"
