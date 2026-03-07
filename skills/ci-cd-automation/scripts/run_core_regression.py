#!/usr/bin/env python3
"""Run core regression suite for the project operations skill."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

COMMANDS = [
    ["python3", "-m", "py_compile", "src/validator.py"],
    ["./venv/bin/python", "tests/test_integration.py"],
    ["./venv/bin/python", "-m", "pytest", "-q", "tests/test_scanner.py", "-q"],
]


def run(cmd):
    print(f"\n>>> {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


if __name__ == "__main__":
    for command in COMMANDS:
        run(command)
    print("\n✅ core regression passed")
