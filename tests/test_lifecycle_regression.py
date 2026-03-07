"""主链生命周期最小回归测试"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.db import Database


def test_due_source_recheck_selection():
    db = Database(ROOT / "data" / "test_lifecycle_regression.db")
    address = "0x00000000000000000000000000000000000000aa"
    db.save_observed_contract(
        address=address,
        first_seen_block=1,
        balance_wei=0,
        is_opensource=False,
        source_code_saved=False,
        bytecode_saved=True,
        source_type="bytecode",
        scan_status="collected",
        metadata={
            "lifecycle_state": "pending-source",
            "source_recheck_pending": True,
            "source_recheck_next_due_at": "2000-01-01T00:00:00+00:00",
            "source_recheck_attempts": 1,
            "priority": "NORMAL",
        },
    )
    due = db.get_due_source_rechecks(limit=10)
    assert any(item["address"] == address for item in due)


def test_source_state_update_and_scan_sync():
    db = Database(ROOT / "data" / "test_lifecycle_regression.db")
    address = "0x00000000000000000000000000000000000000bb"
    db.save_observed_contract(
        address=address,
        first_seen_block=2,
        balance_wei=10**20,
        is_opensource=False,
        source_code_saved=False,
        bytecode_saved=True,
        source_type="bytecode",
        scan_status="collected",
        metadata={
            "lifecycle_state": "pending-source",
            "source_recheck_pending": True,
            "source_recheck_next_due_at": "2000-01-01T00:00:00+00:00",
            "priority": "TOP_PRIORITY",
            "priority_reason": "high_balance_new_contract",
            "monitor_context": {"is_new_contract": True, "balance_wei": str(10**20)},
        },
    )
    db.update_observed_contract_source_state(
        address,
        is_opensource=True,
        source_code_saved=True,
        bytecode_saved=True,
        source_type="source",
        scan_status="collected",
        metadata_patch={
            "lifecycle_state": "source-ready",
            "source_recheck_pending": False,
            "source_recheck_next_due_at": None,
            "source_recheck_attempts": 2,
        },
    )
    stats = db.get_lifecycle_stats()
    assert stats["source_ready"] >= 1
    assert stats["source_ready_unscanned"] >= 1
    db.update_observed_contract_scan_result(
        address,
        "scanned",
        {
            "risk_score": 88,
            "risk_level": "HIGH",
            "total_findings": 3,
            "scan_id": 123,
            "scan_time": "2026-03-07T15:10:00+00:00",
            "summary": {"critical": 1, "high": 2, "medium": 0},
            "priority_level": "TOP_PRIORITY",
            "priority_reason": "high_balance_new_contract",
            "capability_coverage": {"static": True},
            "degraded_flags": [],
        },
    )
    ready_items = db.get_recent_observed_by_status("scanned", limit=20)
    item = next(x for x in ready_items if x["address"] == address)
    meta = item["metadata"]
    assert meta["lifecycle_state"] == "source-ready"
    assert meta["latest_scan"]["risk_score"] == 88
    assert meta["latest_scan"]["priority_reason"] == "high_balance_new_contract"
    assert meta["latest_scan"]["scan_time"] == "2026-03-07T15:10:00+00:00"
    assert meta["latest_scan"]["summary"]["critical"] == 1
    assert meta["priority"] == "TOP_PRIORITY"
    assert meta["priority_reason"] == "high_balance_new_contract"
    stats = db.get_lifecycle_stats()
    assert stats["source_ready_scanned"] >= 1


if __name__ == "__main__":
    test_due_source_recheck_selection()
    test_source_state_update_and_scan_sync()
    print("OK lifecycle regression")
