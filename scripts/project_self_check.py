#!/usr/bin/env python3
"""项目自检查：核心扫描链路 / schema / dashboard 兼容验证

说明：
- CLI 自检中的 import 检查只覆盖“无副作用核心模块”。
- Streamlit UI 模块保留在 `py_compile` + `schema_grep` 范围，避免 bare-mode import
  触发 `ScriptRunContext` / `session_state` 噪音并拖慢自检。
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / "venv" / "bin" / "python"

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


def run(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def check_py_compile() -> bool:
    code, output = run([str(PYTHON), "-m", "py_compile", *CORE_FILES])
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
        except Exception as e:
            ok = False
            print(f"  ERR {mod}: {e}")
    print("  SKIP src.dashboard (Streamlit UI side effects)")
    print("  SKIP src.dashboard_enhanced (Streamlit UI side effects)")
    return ok


def check_integration() -> bool:
    code, output = run([str(PYTHON), "tests/test_integration.py"])
    passed = code == 0 and "5/5" in output
    print("[integration]", "PASS" if passed else "FAIL")
    print("  summary:")
    for line in output.splitlines()[-12:]:
        print("   ", line)
    return passed


def check_schema_grep() -> bool:
    code, output = run([
        "grep", "-R", "capability_coverage\\|degraded_flags\\|risk_distribution\\|summary",
        "-n", "src"
    ])
    print("[schema-grep]", "PASS" if code in (0, 1) else "FAIL")
    if output:
        for line in output.splitlines()[:40]:
            print("   ", line)
    return code in (0, 1)


def check_focus_audit() -> bool:
    code, output = run([str(PYTHON), "scripts/project_focus_audit.py"])
    passed = code == 0 and "ON_TARGET" in output
    print("[focus-audit]", "PASS" if passed else "FAIL")
    for line in output.splitlines()[-12:]:
        print("   ", line)
    return passed


def check_ops_tooling() -> bool:
    code, output = run([str(PYTHON), "scripts/project_ops_check.py"])
    passed = code == 0 and "OPS_TOOLING_OK" in output
    print("[ops-tooling]", "PASS" if passed else "FAIL")
    for line in output.splitlines()[-16:]:
        print("   ", line)
    return passed


if __name__ == "__main__":
    checks = {
        "py_compile": check_py_compile(),
        "imports": check_imports(),
        "schema_grep": check_schema_grep(),
        "integration": check_integration(),
        "focus_audit": check_focus_audit(),
        "ops_tooling": check_ops_tooling(),
    }
    print("\n[summary]")
    for name, ok in checks.items():
        print(f"  {'PASS' if ok else 'FAIL'} {name}")
    if all(checks.values()):
        print("\n✅ 项目核心链路自检查通过")
        raise SystemExit(0)
    print("\n❌ 仍有未收敛项")
    raise SystemExit(1)
