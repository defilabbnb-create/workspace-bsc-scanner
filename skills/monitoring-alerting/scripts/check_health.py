#!/usr/bin/env python3
"""Check core health for scanner runtime and database."""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DB = ROOT / "data" / "scanner.db"


def main():
    status = {
        "database_exists": DB.exists(),
        "database_size_mb": round(DB.stat().st_size / (1024 * 1024), 2) if DB.exists() else 0,
        "tables": [],
    }

    if DB.exists():
        conn = sqlite3.connect(DB)
        try:
            rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
            status["tables"] = [r[0] for r in rows]
        finally:
            conn.close()

    print(json.dumps(status, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
