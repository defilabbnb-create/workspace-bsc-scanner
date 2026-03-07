#!/usr/bin/env python3
"""Generate simple module inventory doc from src/."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "src"
DOC = ROOT / "docs" / "MODULE_INVENTORY.md"


def main():
    DOC.parent.mkdir(exist_ok=True)
    lines = ["# Module Inventory\n\n"]
    for path in sorted(SRC.rglob("*.py")):
        rel = path.relative_to(ROOT)
        lines.append(f"- `{rel}`\n")
    DOC.write_text("".join(lines))
    print(DOC)


if __name__ == "__main__":
    main()
