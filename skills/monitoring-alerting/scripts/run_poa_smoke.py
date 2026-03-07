#!/usr/bin/env python3
"""Run PoA smoke verification from project root."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def main():
    subprocess.run(["python3", "test_e2e_simplified.py"], cwd=ROOT, check=True)
    print("✅ poa smoke passed")


if __name__ == "__main__":
    main()
