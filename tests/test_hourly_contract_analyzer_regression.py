"""小时批分析最小回归测试"""
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.db import Database
from scripts.hourly_contract_analyzer import HourlyContractAnalyzer


def seed_contract(db: Database, address: str, lifecycle_state: str, observed_at: str, metadata: dict | None = None) -> None:
    meta = {
        "lifecycle_state": lifecycle_state,
        "broad_category": "other",
        "subtype": "unknown",
    }
    meta.update(metadata or {})
    db.save_observed_contract(
        address=address,
        first_seen_block=1,
        balance_wei=0,
        is_opensource=(lifecycle_state == "source-ready"),
        source_code_saved=(lifecycle_state == "source-ready"),
        bytecode_saved=True,
        source_type="source" if lifecycle_state == "source-ready" else "bytecode",
        scan_status="collected",
        metadata=meta,
    )
    with db._conn() as conn:
        conn.execute(
            "UPDATE observed_contracts SET observed_at = ?, metadata_json = ? WHERE address = ?",
            (observed_at, json.dumps(meta, ensure_ascii=False), address),
        )


def test_hourly_analyzer_only_selects_source_ready():
    test_db = Database(ROOT / "data" / "test_hourly_regression.db")
    analyzer = HourlyContractAnalyzer()
    analyzer.db = test_db

    now = datetime.now().isoformat()
    earlier = (datetime.now() - timedelta(minutes=20)).isoformat()

    ready_addr = "0x00000000000000000000000000000000000000c1"
    pending_addr = "0x00000000000000000000000000000000000000c2"
    old_ready_addr = "0x00000000000000000000000000000000000000c3"

    seed_contract(test_db, ready_addr, "source-ready", now)
    seed_contract(test_db, pending_addr, "pending-source", now)
    seed_contract(test_db, old_ready_addr, "source-ready", earlier)

    contracts = analyzer.get_pending_contracts(hours_back=1)
    addresses = {item["address"] for item in contracts}

    assert ready_addr in addresses
    assert pending_addr not in addresses
    assert old_ready_addr in addresses


def test_mark_scanned_syncs_latest_scan_and_category():
    test_db = Database(ROOT / "data" / "test_hourly_regression.db")
    analyzer = HourlyContractAnalyzer()
    analyzer.db = test_db

    address = "0x00000000000000000000000000000000000000c4"
    seed_contract(
        test_db,
        address,
        "source-ready",
        datetime.now().isoformat(),
        metadata={"broad_category": "unknown", "subtype": None, "priority": "TOP_PRIORITY"},
    )

    analyzer._mark_scanned(
        address,
        {
            "risk_score": 91,
            "risk_level": "CRITICAL",
            "total_findings": 5,
            "scan_id": 999,
            "priority_level": "TOP_PRIORITY",
            "priority_reason": "high_balance_new_contract",
            "capability_coverage": {"static": True, "bytecode": True},
            "degraded_flags": [],
        },
        "dapp",
        "amm",
    )

    item = next(x for x in test_db.get_recent_observed_by_status("scanned", limit=20) if x["address"] == address)
    meta = item["metadata"]
    assert meta["broad_category"] == "dapp"
    assert meta["subtype"] == "amm"
    assert meta["latest_scan"]["risk_score"] == 91
    assert meta["latest_scan"]["priority_level"] == "TOP_PRIORITY"


def test_preclassified_contract_does_not_require_bytecode_file():
    test_db = Database(ROOT / "data" / "test_hourly_regression.db")
    analyzer = HourlyContractAnalyzer()
    analyzer.db = test_db

    address = "0x00000000000000000000000000000000000000c5"
    seed_contract(
        test_db,
        address,
        "source-ready",
        datetime.now().isoformat(),
        metadata={"broad_category": "token", "subtype": "erc20"},
    )

    calls = []

    def fake_scan(addr: str, use_ai: bool = True, save: bool = True, enable_poa: bool = False):
        calls.append((addr, use_ai, save, enable_poa))
        return {
            "risk_score": 12,
            "risk_level": "LOW",
            "total_findings": 1,
            "scan_id": 1001,
            "priority_level": "NORMAL",
            "priority_reason": "hourly_batch",
            "capability_coverage": {"static": True},
            "degraded_flags": [],
        }

    analyzer.scanner.scan = fake_scan
    analyzer.analyze_batch(limit=10)

    assert any(call[0] == address for call in calls)
    item = next(x for x in test_db.get_recent_observed_by_status("scanned", limit=20) if x["address"] == address)
    meta = item["metadata"]
    assert meta["broad_category"] == "token"
    assert meta["subtype"] == "erc20"
    assert meta["latest_scan"]["risk_score"] == 12


if __name__ == "__main__":
    test_hourly_analyzer_only_selects_source_ready()
    test_mark_scanned_syncs_latest_scan_and_category()
    test_preclassified_contract_does_not_require_bytecode_file()
    print("OK hourly regression")
