"""scanner 保存后同步 observed_contracts 的最小回归测试"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.db import Database
from src.scanner import Scanner


class DummyOrchestrator:
    async def orchestrate(self, **kwargs):
        return {
            "address": kwargs["address"],
            "network": kwargs["network"],
            "risk_score": 77,
            "risk_level": "HIGH",
            "total_findings": 2,
            "findings": [],
            "contract_name": "TestContract",
            "capability_coverage": {"static": True},
            "degraded_flags": [],
            "priority_level": "TOP_PRIORITY",
            "priority_reason": "high_balance_new_contract",
            "scan_time": "2026-03-07T15:00:00+00:00",
            "summary": {"critical": 0, "high": 1, "medium": 1},
        }


def test_scanner_save_also_syncs_observed_contract():
    db = Database(ROOT / "data" / "test_scanner_sync_regression.db")
    address = "0x00000000000000000000000000000000000000d1"
    db.save_observed_contract(
        address=address,
        first_seen_block=10,
        balance_wei=10**20,
        is_opensource=True,
        source_code_saved=True,
        bytecode_saved=True,
        source_type="source",
        scan_status="collected",
        metadata={
            "lifecycle_state": "source-ready",
            "priority": "TOP_PRIORITY",
            "priority_reason": "high_balance_new_contract",
            "monitor_context": {"is_new_contract": True, "balance_wei": str(10**20)},
        },
    )

    scanner = Scanner(enable_telegram_push=False)
    scanner.db = db
    scanner._fp_rules = set()
    scanner.orchestrator = DummyOrchestrator()

    report = scanner.scan(address, use_ai=False, save=True)
    assert report["scan_id"] is not None

    item = next(x for x in db.get_recent_observed_by_status("scanned", limit=20) if x["address"] == address)
    meta = item["metadata"]
    assert meta["lifecycle_state"] == "source-ready"
    assert meta["latest_scan"]["risk_score"] == 77
    assert meta["latest_scan"]["contract_name"] == "TestContract"
    assert meta["latest_scan"]["scan_time"] == "2026-03-07T15:00:00+00:00"
    assert meta["latest_scan"]["summary"]["high"] == 1
    assert meta["priority"] == "TOP_PRIORITY"
    assert meta["priority_reason"] == "high_balance_new_contract"


if __name__ == "__main__":
    test_scanner_save_also_syncs_observed_contract()
    print("OK scanner sync regression")
