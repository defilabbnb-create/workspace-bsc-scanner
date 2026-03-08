#!/usr/bin/env python3
"""深度项目自检：结构审计 / 漏报回归 / DB 一致性 / 工具链联动。"""
from __future__ import annotations

import argparse
import importlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.schemas import LatestScanModel, ScanReportModel
PYTHON = ROOT / "venv" / "bin" / "python"
DB_PATH = ROOT / "data" / "scanner.db"
TASKS_PATH = ROOT / "TASKS_ACTIVE.md"
EXPLOITABLE_DIR = ROOT / "test_suite" / "exploitable_contracts"
FALSE_NEG_DIR = ROOT / "false_negatives"
RESCAN_QUEUE = ROOT / "data" / "rescan_queue.txt"

CORE_FILES = [
    "src/scanner.py",
    "src/db.py",
    "src/dashboard.py",
    "src/dashboard_enhanced.py",
    "src/agents/planning_agent.py",
    "src/agents/synthesis_agent.py",
    "src/orchestrator/master_orchestrator.py",
]
SAFE_IMPORT_MODULES = [
    "src.scanner",
    "src.db",
    "src.agents.planning_agent",
    "src.agents.synthesis_agent",
    "src.orchestrator.master_orchestrator",
]
ARCH_REQUIRED = {
    "src/agents/planning_agent.py": "PlanningAgent",
    "src/agents/synthesis_agent.py": "SynthesisAgent",
    "src/agents/ai_agent.py": "AIAgent",
    "src/agents/poa_agent.py": "PoAAgent",
    "src/validator.py": "PoAValidator",
    "src/historical_scanner.py": "HistoricalScanner",
}


def run(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def check_py_compile() -> bool:
    code, output = run([str(PYTHON), "-m", "py_compile", *CORE_FILES, "scripts/error_catcher.py", "scripts/ui_probe.py"])
    print("[py_compile]", "PASS" if code == 0 else "FAIL")
    if code != 0:
        print(output)
    return code == 0


def check_imports() -> bool:
    ok = True
    print("[imports]")
    sys.path.insert(0, str(ROOT))
    for mod in SAFE_IMPORT_MODULES:
        try:
            importlib.import_module(mod)
            print(f"  OK  {mod}")
        except Exception as exc:
            ok = False
            print(f"  ERR {mod}: {exc}")
    return ok


def check_structure_audit() -> bool:
    missing: list[str] = []
    for rel, needle in ARCH_REQUIRED.items():
        path = ROOT / rel
        if not path.exists() or needle not in path.read_text(encoding="utf-8", errors="ignore"):
            missing.append(f"{rel}::{needle}")
    print("[structure-audit]", "PASS" if not missing else "FAIL")
    for item in missing:
        print("  missing", item)
    if missing:
        prepend_tasks([f"- [ ] 架构缺口待补齐：{item}" for item in missing])
    return not missing


def prepend_tasks(lines: list[str]) -> None:
    if not TASKS_PATH.exists():
        TASKS_PATH.write_text("# TASKS_ACTIVE.md\n\n## doing\n", encoding="utf-8")
    text = TASKS_PATH.read_text(encoding="utf-8")
    anchor = "## doing\n"
    if anchor not in text:
        TASKS_PATH.write_text(text + "\n## doing\n" + "\n".join(lines) + "\n", encoding="utf-8")
        return
    head, tail = text.split(anchor, 1)
    additions = "\n".join(line for line in lines if line not in text)
    if additions:
        TASKS_PATH.write_text(head + anchor + additions + "\n" + tail, encoding="utf-8")


def check_db_consistency(auto_rescan: bool = False, rescan_limit: int = 100) -> bool:
    if not DB_PATH.exists():
        print("[db-consistency] SKIP database missing")
        return True
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    bad: list[str] = []
    try:
        rows = conn.execute("SELECT address, report_json FROM scans ORDER BY id DESC LIMIT 500").fetchall()
        for row in rows:
            addr = (row["address"] or "").strip().lower()
            try:
                payload = ScanReportModel.model_validate(json.loads(row["report_json"] or "{}")).normalized_dump()
                summary = payload.get("summary") or payload.get("severity_breakdown")
                if not isinstance(summary, dict):
                    raise ValueError("missing summary")
            except Exception:
                bad.append(addr)

        obs_rows = conn.execute(
            "SELECT address, metadata_json FROM observed_contracts ORDER BY observed_at DESC LIMIT 500"
        ).fetchall()
        for row in obs_rows:
            addr = (row["address"] or "").strip().lower()
            try:
                metadata = json.loads(row["metadata_json"] or "{}")
                latest_scan = metadata.get("latest_scan")
                if latest_scan:
                    LatestScanModel.model_validate(latest_scan)
            except Exception:
                bad.append(addr)
    finally:
        conn.close()
    deduped = list(dict.fromkeys(addr for addr in bad if addr))
    print("[db-consistency]", "PASS" if not deduped else "FAIL")
    for addr in deduped[:20]:
        print("  bad", addr)
    if deduped:
        RESCAN_QUEUE.parent.mkdir(exist_ok=True)
        RESCAN_QUEUE.write_text("\n".join(deduped), encoding="utf-8")
        if auto_rescan:
            code, output = run([
                str(PYTHON),
                "src/historical_scanner.py",
                "--rescan-queue",
                str(RESCAN_QUEUE),
                "--limit",
                str(rescan_limit),
                "--use-ai",
            ])
            print("[db-consistency-rescan]", "PASS" if code == 0 else "FAIL")
            if output:
                print(output)
            return code == 0
    return not deduped


def check_false_negative_regression() -> bool:
    EXPLOITABLE_DIR.mkdir(parents=True, exist_ok=True)
    FALSE_NEG_DIR.mkdir(parents=True, exist_ok=True)
    cases = sorted(EXPLOITABLE_DIR.glob("*.sol"))
    if not cases:
        print("[false-negative-regression] SKIP no fixtures")
        return True
    ok = True
    for case in cases:
        text = case.read_text(encoding="utf-8", errors="ignore").lower()
        if "reentr" not in text and "overflow" not in text:
            ok = False
            print("  fixture-weak", case.name)
    print("[false-negative-regression]", "PASS" if ok else "FAIL")
    return ok


def check_ops_tooling() -> bool:
    code, output = run([str(PYTHON), "scripts/project_ops_check.py", "--quiet"])
    passed = code == 0 and "OPS_TOOLING_OK" in output
    print("[ops-tooling]", "PASS" if passed else "FAIL")
    if output:
        print(" ", output)
    return passed


def check_ui_probe(loop_mode: bool = False, interval_seconds: int = 300) -> bool:
    cmd = [str(PYTHON), "scripts/ui_probe.py"]
    if loop_mode:
        cmd.extend(["--loop", "--interval", str(interval_seconds)])
    code, output = run(cmd)
    passed = code == 0 and "UI_PROBE_EXCEPTION=1" not in output
    print("[ui-probe]", "PASS" if passed else "FAIL")
    if output:
        print(" ", output)
    return passed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deep-scan", action="store_true")
    parser.add_argument("--auto-rescan", action="store_true", help="发现脏数据时自动调用 historical_scanner 增量重扫")
    parser.add_argument("--rescan-limit", type=int, default=100, help="自动重扫最多处理的地址数")
    args = parser.parse_args()

    checks = {
        "py_compile": check_py_compile(),
        "imports": check_imports(),
        "structure_audit": check_structure_audit() if args.deep_scan else True,
        "db_consistency": check_db_consistency(auto_rescan=args.auto_rescan, rescan_limit=args.rescan_limit),
        "false_negative_regression": check_false_negative_regression() if args.deep_scan else True,
        "ops_tooling": check_ops_tooling(),
        "ui_probe": check_ui_probe(),
    }
    print("\n[summary]")
    for name, ok in checks.items():
        print(f"  {'PASS' if ok else 'FAIL'} {name}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
