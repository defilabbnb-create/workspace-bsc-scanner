#!/usr/bin/env python3
"""项目目的偏移审计：检查当前优化是否仍围绕主链路目标"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / "venv" / "bin" / "python"

CORE_PATHS = [
    ROOT / "src" / "scanner.py",
    ROOT / "src" / "db.py",
    ROOT / "src" / "dashboard.py",
    ROOT / "src" / "dashboard_enhanced.py",
    ROOT / "src" / "orchestrator" / "master_orchestrator.py",
    ROOT / "src" / "agents" / "planning_agent.py",
    ROOT / "src" / "agents" / "synthesis_agent.py",
]

CHECKS = {
    "scanner_uses_master_orchestrator": (
        ROOT / "src" / "scanner.py",
        [r"MasterOrchestrator", r"orchestrate\("]
    ),
    "schema_has_capability_fields": (
        ROOT / "src" / "scanner.py",
        [r"capability_coverage", r"degraded_flags"]
    ),
    "db_has_risk_distribution": (
        ROOT / "src" / "db.py",
        [r"risk_distribution", r"today_scans"]
    ),
    "planner_exports_degraded_mode": (
        ROOT / "src" / "agents" / "planning_agent.py",
        [r"capability_coverage", r"degraded_flags"]
    ),
    "synthesis_exports_schema": (
        ROOT / "src" / "agents" / "synthesis_agent.py",
        [r"summary", r"capability_coverage", r"degraded_flags"]
    ),
    "dashboard_reads_new_schema": (
        ROOT / "src" / "dashboard.py",
        [r"today_scans", r"contract_name", r"capability_coverage"]
    ),
}

PRIORITY_NOTES = [
    "P0: 保持 scanner -> orchestrator -> agents -> synthesis 主链路纯净",
    "P0: 报告 schema 继续统一，避免 dashboard / db / scanner 断层",
    "P1: 清理 core path 中低价值兼容残留",
    "P1: 保持 slither_available 真实环境探测，避免回退到硬编码",
    "P2: 非主链路 TODO（offensive / cloud / 外部 API）暂不抢占核心资源",
]


def run(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def contains_all(path: Path, patterns: list[str]) -> bool:
    text = path.read_text(encoding="utf-8")
    return all(re.search(p, text) for p in patterns)


def main() -> int:
    print("[purpose-audit]")
    ok = True

    for name, (path, patterns) in CHECKS.items():
        passed = contains_all(path, patterns)
        print(f"  {'PASS' if passed else 'FAIL'} {name}")
        ok = ok and passed

    code, todo_output = run([
        "grep", "-R", "TODO\\|FIXME\\|HACK", "-n",
        "src/scanner.py", "src/db.py", "src/dashboard.py",
        "src/dashboard_enhanced.py", "src/orchestrator/master_orchestrator.py",
        "src/agents/planning_agent.py", "src/agents/synthesis_agent.py",
    ])
    print("\n[core-todo-scan]")
    if todo_output:
        print(todo_output)
    else:
        print("  clean")

    print("\n[priority]")
    for note in PRIORITY_NOTES:
        print(f"  - {note}")

    print("\n[result]")
    if ok:
        print("  ON_TARGET: 当前优化仍围绕主链路目标，没有明显走偏")
        return 0

    print("  OFF_TARGET: 存在核心主链路未收敛项")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
