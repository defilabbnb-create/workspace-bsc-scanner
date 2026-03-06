"""主扫描器 - 串联所有模块（整合 MasterOrchestrator）"""
import asyncio
import logging
import os
from datetime import datetime
from typing import Optional
from src.config import Config
from src.orchestrator import MasterOrchestrator
from src.db import Database

log = logging.getLogger(__name__)


class Scanner:
    """
    主扫描器 - 整合 MasterOrchestrator 与多智能体系统

    保持向后兼容的同步接口，内部使用异步 orchestrator
    """

    def __init__(self, config=None, enable_telegram_push=None, network: str = "bsc_mainnet"):
        self.config = config or Config.load()
        self.network = network

        # 使用新的 MasterOrchestrator
        self.orchestrator = MasterOrchestrator()

        # 数据库（用于持久化和误报过滤）
        self.db = Database()
        self._fp_rules = set(self.db.get_false_positive_rules())

        # Telegram 推送（可选）
        self.enable_telegram_push = enable_telegram_push if enable_telegram_push is not None else os.getenv("TG_PUSH") == "1"
        self.telegram_pusher = None
        if self.enable_telegram_push:
            try:
                from src.telegram_pusher import TelegramPusher
                self.telegram_pusher = TelegramPusher(target=os.getenv("TG_TARGET", "David"))
                log.info("✅ Telegram 推送已启用")
            except Exception as e:
                log.warning("⚠️ Telegram 推送初始化失败: %s", e)

    def scan(
        self,
        address: str,
        use_ai: bool = True,
        save: bool = True,
        enable_poa: bool = False,
        network: Optional[str] = None,
        monitor_context: Optional[dict] = None,
    ) -> dict:
        """
        扫描单个合约地址

        Args:
            address: 合约地址
            use_ai: 是否启用 AI 审计
            save: 是否保存到数据库
            enable_poa: 是否生成 PoA
            network: 目标网络（默认使用初始化时的网络）

        Returns:
            扫描报告字典
        """
        address = address.strip().lower()
        target_network = network or self.network

        log.info("Scanning %s on %s...", address, target_network)

        # 使用 MasterOrchestrator 执行异步扫描
        try:
            report = asyncio.run(
                self.orchestrator.orchestrate(
                    address=address,
                    network=target_network,
                    enable_ai=use_ai,
                    enable_poa=enable_poa,
                    monitor_context=monitor_context,
                )
            )
        except Exception as e:
            log.error("Orchestration failed: %s", e)
            # 返回错误报告
            return {
                "address": address,
                "network": target_network,
                "status": "error",
                "error": str(e),
                "risk_score": 0,
                "risk_level": "UNKNOWN",
                "total_findings": 0,
                "findings": []
            }

        # 统一 orchestrator 报告结构，兼容旧存储/展示层
        report.setdefault("address", address)
        report.setdefault("network", target_network)
        report.setdefault("timestamp", datetime.now().isoformat())
        report.setdefault("scan_time", report.get("timestamp", datetime.now().isoformat()))
        report.setdefault("summary", report.get("severity_breakdown", {}))
        report.setdefault("contract_name", report.get("name", report.get("contract_name", "")))
        report.setdefault("capability_coverage", {})
        report.setdefault("degraded_flags", [])
        report.setdefault("priority_level", monitor_context.get("priority") if monitor_context else "NORMAL")
        report.setdefault("priority_reason", monitor_context.get("reason") if monitor_context else "")
        report.setdefault("interrupts_background_jobs", bool(monitor_context.get("interrupt_background_jobs")) if monitor_context else False)

        # 过滤已知误报
        if self._fp_rules and report.get("findings"):
            before = len(report["findings"])
            report["findings"] = [
                f for f in report["findings"]
                if f.get("rule_id") not in self._fp_rules
            ]
            filtered = before - len(report["findings"])
            if filtered:
                log.info("  Filtered %d known false positives", filtered)
                report["total_findings"] = len(report["findings"])

        # 持久化
        if save:
            try:
                scan_id = self.db.save_scan(report)
                report["scan_id"] = scan_id
                self.db.update_observed_contract_scan_result(address, 'scanned', report)
                log.info("  Saved scan #%d", scan_id)
            except Exception as e:
                log.warning("  Failed to save scan: %s", e)

        # Telegram 推送（高危合约）
        if self.telegram_pusher and report.get("risk_score", 0) >= 80:
            try:
                self.telegram_pusher.push(report)
            except Exception as e:
                log.warning("  Telegram 推送失败: %s", e)

        log.info(
            "  Done: risk=%d/%s, findings=%d",
            report.get("risk_score", 0),
            report.get("risk_level", "UNKNOWN"),
            report.get("total_findings", 0)
        )
        return report
    
    def scan_batch(
        self,
        addresses: list[str],
        use_ai: bool = True,
        enable_poa: bool = False,
        network: Optional[str] = None,
    ) -> list[dict]:
        """批量扫描"""
        results = []
        for i, addr in enumerate(addresses, 1):
            log.info("[%d/%d] %s", i, len(addresses), addr)
            try:
                report = self.scan(
                    addr,
                    use_ai=use_ai,
                    enable_poa=enable_poa,
                    network=network,
                )
                results.append(report)
            except Exception as e:
                log.error("Failed to scan %s: %s", addr, e)
                results.append({"address": addr, "error": str(e)})
        return results
    
    def get_leaderboard(self, limit=20) -> list[dict]:
        """获取风险排行榜"""
        return self.db.get_leaderboard(limit)

    def get_statistics(self) -> dict:
        """获取 orchestrator 统计信息"""
        return self.orchestrator.get_statistics()
    
    @staticmethod
    def _analyze_bytecode_opcodes(bytecode: str) -> list[dict]:
        """按 EVM opcode 逐字节解析，避免误匹配"""
        findings = []
        bc = bytes.fromhex(bytecode.removeprefix("0x"))
        i = 0
        has_selfdestruct = False
        has_delegatecall = False
        has_create2 = False
        
        while i < len(bc):
            op = bc[i]
            if op == 0xFF:
                has_selfdestruct = True
            elif op == 0xF4:
                has_delegatecall = True
            elif op == 0xF5:
                has_create2 = True
            # 跳过 PUSH 指令的数据字节
            if 0x5F <= op <= 0x7F:  # PUSH0..PUSH32
                i += (op - 0x5F) + 1
            else:
                i += 1
        
        if has_selfdestruct:
            findings.append({
                "rule_id": "bytecode_selfdestruct",
                "severity": "high",
                "description": "字节码中检测到 SELFDESTRUCT 操作码（0xFF），合约可被销毁",
                "line": "", "code": "", "contract": "",
            })
        if has_delegatecall:
            findings.append({
                "rule_id": "bytecode_delegatecall",
                "severity": "medium",
                "description": "字节码中检测到 DELEGATECALL 操作码（0xF4），可能是代理合约",
                "line": "", "code": "", "contract": "",
            })
        if has_create2:
            findings.append({
                "rule_id": "bytecode_create2",
                "severity": "medium",
                "description": "字节码中检测到 CREATE2 操作码（0xF5），可部署确定性地址合约",
                "line": "", "code": "", "contract": "",
            })
        
        return findings
