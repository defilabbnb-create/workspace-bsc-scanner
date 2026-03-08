#!/bin/zsh
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner
exec ./venv/bin/python scripts/error_catcher.py >> data/error_catcher_daemon.log 2>&1
