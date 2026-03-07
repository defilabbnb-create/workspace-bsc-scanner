#!/usr/bin/env python3
"""Basic secret exposure checks for tracked production files."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PATTERNS = [
    "sk-[A-Za-z0-9]{20,}",
    "AKIA[0-9A-Z]{16}",
    "BEGIN PRIVATE KEY",
    "[0-9]{8,}:[A-Za-z0-9_-]{20,}",
]
EXCLUDE_GLOBS = [
    "skills/**",
    "memory/**",
    "docs/**",
]


def main():
    hits = []
    for pattern in PATTERNS:
        cmd = ["git", "grep", "-nE", pattern, "HEAD", "--", "."]
        cmd.extend([f":(exclude){glob}" for glob in EXCLUDE_GLOBS])
        result = subprocess.run(
            cmd,
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if result.stdout.strip():
            hits.append({"pattern": pattern, "matches": result.stdout.strip().splitlines()[:20]})

    if hits:
        for hit in hits:
            print(f"PATTERN: {hit['pattern']}")
            for line in hit["matches"]:
                print(line)
        sys.exit(1)

    print("✅ no tracked secret pattern hits in production paths")


if __name__ == "__main__":
    main()
