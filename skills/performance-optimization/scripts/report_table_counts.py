#!/usr/bin/env python3
"""Quick sqlite table count report aligned with current scanner schema."""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DB = ROOT / "data" / "scanner.db"
CANONICAL_TABLES = ["scans", "findings", "observed_contracts", "feedback"]
LEGACY_ALIASES = {"contracts": "scans"}


def main():
    if not DB.exists():
        raise SystemExit(f"database missing: {DB}")

    conn = sqlite3.connect(DB)
    try:
        existing_tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }

        result = {}
        for table in CANONICAL_TABLES:
            if table in existing_tables:
                count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                result[table] = count
            else:
                result[table] = "missing"

        for alias, target in LEGACY_ALIASES.items():
            if target in result and result[target] != "missing":
                result[f"legacy_alias:{alias}"] = {
                    "maps_to": target,
                    "count": result[target],
                }
            else:
                result[f"legacy_alias:{alias}"] = "missing"

        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
