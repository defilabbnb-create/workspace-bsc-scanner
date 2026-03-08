#!/bin/zsh
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner
exec ./venv/bin/python scripts/ui_probe.py --loop --interval 300 >> data/ui_probe_daemon.log 2>&1
