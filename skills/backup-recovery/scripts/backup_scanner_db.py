#!/usr/bin/env python3
"""Create a timestamped backup of scanner.db."""
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DB = ROOT / "data" / "scanner.db"
BACKUP_DIR = ROOT / "backups"


def main():
    if not DB.exists():
        raise SystemExit(f"database missing: {DB}")

    BACKUP_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = BACKUP_DIR / f"scanner_{timestamp}.db"
    shutil.copy2(DB, target)
    print(target)


if __name__ == "__main__":
    main()
