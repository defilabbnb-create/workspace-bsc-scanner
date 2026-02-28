"""主扫描器 - 串联所有模块"""
import logging
from .config import Config
from .bscscan_api import BscScanAPI
from .static_analyzer import StaticAnalyzer
from .ai_auditor import AIAuditor
from .report import ReportGenerator
from .db import Database

log = logging.getLogger(__name__)


class Scanner:
    def __init__(self, config=None):
        self.config = config or Config.load()
        self.bscscan = BscScanAPI()
        self.static = StaticAnalyzer()
        self.ai = AIAuditor()
        self.db = Database()
        self._fp_rules = set(self.db.get_false_positive_rules())
    
    def scan(self, address: str, use_ai: bool = True, save: bool = True) -> dict:
        """扫描单个合约地址"""
        address = address.strip().lower()
        log.info("Scanning %s ...", address)
        
        # 1. 获取合约信息
        contract_info = self.bscscan.get_source_code(address) or {}
        balance = self.bscscan.get_balance(address)
        contract_info["balance_bnb"] = balance
        
        findings = []
        
        # 2. 静态分析
        source = contract_info.get("source", "")
        if source:
            log.info("  Static analysis (source available)...")
            static_findings = self.static.analyze(
                source,
                contract_name=contract_info.get("name", ""),
                compiler=contract_info.get("compiler", "")
            )
            findings.extend(static_findings)
        else:
            # 无源码，尝试字节码
            log.info("  No source code, fetching bytecode...")
            bytecode = self.bscscan.get_bytecode(address)
            if bytecode:
                contract_info["has_bytecode"] = True
                # 字节码基础检查
                if "ff" in bytecode.lower():  # SELFDESTRUCT opcode
                    findings.append({
                        "rule_id": "bytecode_selfdestruct",
                        "severity": "high",
                        "description": "字节码中检测到 SELFDESTRUCT 操作码",
                        "line": "", "code": "", "contract": "",
                    })
                if "f4" in bytecode.lower():  # DELEGATECALL opcode
                    findings.append({
                        "rule_id": "bytecode_delegatecall",
                        "severity": "medium",
                        "description": "字节码中检测到 DELEGATECALL 操作码",
                        "line": "", "code": "", "contract": "",
                    })
        
        # 3. AI 审计
        if use_ai:
            log.info("  AI audit...")
            if source:
                ai_findings = self.ai.audit_source(source)
            elif contract_info.get("has_bytecode"):
                bytecode = self.bscscan.get_bytecode(address)
                ai_findings = self.ai.audit_bytecode(bytecode) if bytecode else []
            else:
                ai_findings = []
            findings.extend(ai_findings)
        
        # 4. 过滤已知误报
        if self._fp_rules:
            before = len(findings)
            findings = [f for f in findings if f["rule_id"] not in self._fp_rules]
            filtered = before - len(findings)
            if filtered:
                log.info("  Filtered %d known false positives", filtered)
        
        # 5. 生成报告
        report = ReportGenerator.generate(address, contract_info, findings)
        report["balance_bnb"] = balance
        
        # 6. 持久化
        if save:
            scan_id = self.db.save_scan(report)
            report["scan_id"] = scan_id
            log.info("  Saved scan #%d", scan_id)
        
        log.info("  Done: risk=%d/%s, findings=%d",
                 report["risk_score"], report["risk_level"], len(findings))
        return report
    
    def scan_batch(self, addresses: list[str], use_ai: bool = True) -> list[dict]:
        """批量扫描"""
        results = []
        for i, addr in enumerate(addresses, 1):
            log.info("[%d/%d] %s", i, len(addresses), addr)
            try:
                report = self.scan(addr, use_ai=use_ai)
                results.append(report)
            except Exception as e:
                log.error("Failed to scan %s: %s", addr, e)
                results.append({"address": addr, "error": str(e)})
        return results
    
    def get_leaderboard(self, limit=20) -> list[dict]:
        """获取风险排行榜"""
        return self.db.get_leaderboard(limit)
