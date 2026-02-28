"""端到端测试"""
import sys
import pytest
import tempfile
import sqlite3
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestBscChain:
    def test_connection(self):
        from src.bsc_chain import BscChain
        chain = BscChain()
        block = chain.get_block_number()
        assert isinstance(block, int)
        assert block > 40_000_000  # BSC 早就过 4000 万了

    def test_balance(self):
        from src.bsc_chain import BscChain
        chain = BscChain()
        # PancakeSwap Router V2
        balance = chain.get_balance("0x10ED43C718714eb63d5aA57B78B54704E256024E")
        assert isinstance(balance, float)
        assert balance >= 0

    def test_bytecode(self):
        from src.bsc_chain import BscChain
        chain = BscChain()
        # PancakeSwap Router V2 一定有字节码
        bc = chain.get_bytecode("0x10ED43C718714eb63d5aA57B78B54704E256024E")
        assert bc is not None
        assert len(bc) > 100


class TestStaticAnalyzer:
    def test_patterns(self):
        from src.static_analyzer import StaticAnalyzer
        sa = StaticAnalyzer()
        # 故意写有漏洞的代码
        vuln_code = """
        pragma solidity ^0.7.0;
        contract Bad {
            address public owner;
            function withdraw() public {
                msg.sender.call{value: address(this).balance}("");
                balances[msg.sender] = 0;
            }
            function auth() public {
                require(tx.origin == owner);
            }
        }
        """
        findings = sa.analyze(vuln_code)
        assert isinstance(findings, list)
        # 应该检测到 tx.origin 和/或 call 后写状态
        rule_ids = [f.get("rule_id", "") for f in findings]
        assert len(findings) > 0


class TestBytecodeOpcodes:
    def test_selfdestruct_detection(self):
        from src.scanner import Scanner
        # 构造包含 SELFDESTRUCT (0xFF) 的字节码
        # PUSH1 0x00 SELFDESTRUCT = 0x60 0x00 0xFF
        bc = "0x6000ff"
        findings = Scanner._analyze_bytecode_opcodes(bc)
        rule_ids = [f["rule_id"] for f in findings]
        assert "bytecode_selfdestruct" in rule_ids

    def test_delegatecall_detection(self):
        from src.scanner import Scanner
        # PUSH1 0x00 ... DELEGATECALL = 0x60 0x00 0xF4
        bc = "0x6000f4"
        findings = Scanner._analyze_bytecode_opcodes(bc)
        rule_ids = [f["rule_id"] for f in findings]
        assert "bytecode_delegatecall" in rule_ids

    def test_clean_bytecode(self):
        from src.scanner import Scanner
        # 普通字节码，无危险 opcode
        bc = "0x6080604052"  # PUSH1 0x80 PUSH1 0x40 MSTORE
        findings = Scanner._analyze_bytecode_opcodes(bc)
        assert len(findings) == 0

    def test_push32_skip(self):
        from src.scanner import Scanner
        # PUSH32 后面跟 32 字节数据，其中包含 0xFF 但不应被检测
        # 7F + 32 bytes (含 0xFF) + STOP
        bc = "0x7f" + "00" * 31 + "ff" + "00"
        findings = Scanner._analyze_bytecode_opcodes(bc)
        # 0xFF 在 PUSH32 数据中，不应被检测为 SELFDESTRUCT
        assert len(findings) == 0


class TestDatabase:
    @staticmethod
    def _make_report(address="0xtest", score=75, level="HIGH", findings=None):
        from datetime import datetime
        return {
            "address": address,
            "contract_name": "TestContract",
            "compiler": "solc-0.8.0",
            "is_proxy": False,
            "risk_score": score,
            "risk_level": level,
            "total_findings": len(findings or []),
            "findings": findings or [],
            "balance_bnb": 1.0,
            "scan_time": datetime.now().isoformat(),
            "severity_counts": {"critical": 0, "high": 0, "medium": 0, "low": 0},
        }

    def test_crud(self):
        from src.db import Database
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        db = Database(db_path)
        report = self._make_report(
            "0xtest123", 75, "HIGH",
            [{"rule_id": "test", "severity": "high", "description": "test finding"}]
        )
        scan_id = db.save_scan(report)
        assert isinstance(scan_id, int)
        assert scan_id > 0

    def test_stats(self):
        from src.db import Database
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        db = Database(db_path)
        for score, level in [(85, "HIGH"), (45, "MEDIUM"), (15, "LOW")]:
            db.save_scan(self._make_report(f"0xtest{score}", score, level))
        stats = db.get_stats()
        assert stats["total"] == 3

    def test_leaderboard(self):
        from src.db import Database
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        db = Database(db_path)
        for i in range(5):
            db.save_scan(self._make_report(f"0xlead{i}", i * 20, "LOW"))
        rows = db.get_leaderboard(limit=3)
        assert len(rows) <= 3
        # 应该按 risk_score 降序
        if len(rows) >= 2:
            assert rows[0]["risk_score"] >= rows[1]["risk_score"]


class TestReportGenerator:
    def test_generate(self):
        from src.report import ReportGenerator
        info = {"bytecode": "0x6080", "balance_bnb": 1.0}
        findings = [{"rule_id": "test", "severity": "high", "description": "test"}]
        report = ReportGenerator.generate("0xabc", info, findings)
        assert report["address"] == "0xabc"
        assert "risk_score" in report
        assert "risk_level" in report

    def test_to_json(self):
        from src.report import ReportGenerator
        report = {"address": "0x123", "risk_score": 50, "findings": []}
        j = ReportGenerator.to_json(report)
        assert isinstance(j, str)
        assert "0x123" in j

    def test_to_markdown(self):
        from src.report import ReportGenerator
        from datetime import datetime
        report = {
            "address": "0x123", "risk_score": 50, "risk_level": "MEDIUM",
            "contract_name": "Test", "compiler": "solc-0.8.0", "is_proxy": False,
            "scan_time": datetime.now().isoformat(), "findings": [],
            "total_findings": 0,
            "summary": {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0},
            "severity_counts": {"critical": 0, "high": 0, "medium": 0, "low": 0},
        }
        md = ReportGenerator.to_markdown(report)
        assert isinstance(md, str)
        assert "0x123" in md


class TestScannerNoAI:
    """完整扫描流程（不含 AI，快速）"""
    def test_scan_pancakeswap(self):
        from src.scanner import Scanner
        s = Scanner()
        report = s.scan(
            "0x10ED43C718714eb63d5aA57B78B54704E256024E",
            use_ai=False,
            save=False
        )
        assert report["address"] == "0x10ed43c718714eb63d5aa57b78b54704e256024e"
        assert "risk_score" in report
        assert "risk_level" in report
        assert isinstance(report["findings"], list)
