#!/usr/bin/env python3
"""Quick sqlite table count report for performance review."""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DB = ROOT / "data" / "scanner.db"
TABLES = ["contracts", "findings", "observed_contracts"]


def main():
    if not DB.exists():
        raise SystemExit(f"database missing: {DB}")

    conn = sqlite3.connect(DB)
    try:
        result = {}
        for table in TABLES:
            try:
                count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                result[table] = count
            except sqlite3.Error as exc:
                result[table] = f"error: {exc}"
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
