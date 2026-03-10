#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/Users/v188/workspace-bsc-scanner/deployment/multi-agent-pinyin/projects/colima-control-center')
SUMMARY = ROOT / '06_jueding' / 'progress_summary.py'


def run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, cwd=ROOT.parent.parent.parent, text=True, capture_output=True)
    if result.stdout:
        print(result.stdout, end='')
    if result.stderr:
        print(result.stderr, end='', file=sys.stderr)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(description='chanpin autopilot control-plane reconcile runner')
    parser.add_argument('--summary-only', action='store_true', help='Only regenerate watchdog report without reconcile')
    args = parser.parse_args()

    cmd = ['python3', str(SUMMARY)]
    if args.summary_only:
        cmd.append('--summary')
    else:
        cmd.append('--reconcile')
    run(cmd)


if __name__ == '__main__':
    main()
