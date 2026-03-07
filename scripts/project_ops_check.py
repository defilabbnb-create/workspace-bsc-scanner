#!/usr/bin/env python3
"""Unified safe operations self-check using executable skill tooling."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable

SAFE_COMMANDS = [
    [PYTHON, "skills/ci-cd-automation/scripts/run_core_regression.py"],
    [PYTHON, "skills/monitoring-alerting/scripts/check_health.py"],
    [PYTHON, "skills/performance-optimization/scripts/report_table_counts.py"],
    [PYTHON, "skills/security-hardening/scripts/check_secret_patterns.py"],
    [PYTHON, "skills/auto-docs/scripts/generate_module_inventory.py"],
]

OPTIONAL_COMMANDS = [
    [PYTHON, "skills/backup-recovery/scripts/backup_scanner_db.py"],
    [PYTHON, "skills/monitoring-alerting/scripts/run_poa_smoke.py"],
]


def run(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def main() -> int:
    include_optional = "--with-optional" in sys.argv
    quiet = "--quiet" in sys.argv
    commands = list(SAFE_COMMANDS)
    if include_optional:
        commands.extend(OPTIONAL_COMMANDS)

    ok = True
    if not quiet:
        print("[ops-tooling]")
    for cmd in commands:
        code, output = run(cmd)
        if not quiet:
            print(f"  {'OK ' if code == 0 else 'ERR'} {' '.join(cmd[1:])}")
            tail = output.splitlines()[-8:] if output else []
            for line in tail:
                print(f"    {line}")
        if code != 0:
            ok = False

    if ok:
        print("OPS_TOOLING_OK")
        return 0
    print("OPS_TOOLING_FAIL")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
