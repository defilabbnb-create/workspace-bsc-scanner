"""Telegram 推送模块 - 通过 OpenClaw 推送高质量信号"""
import logging
import subprocess
import json
from typing import Optional

log = logging.getLogger(__name__)


class TelegramPusher:
    """通过 OpenClaw message 工具推送到 Telegram"""
    
    def __init__(self, target: str = "David", dry_run: bool = False):
        """
        Args:
            target: Telegram 目标用户/群组
            dry_run: 测试模式，不实际发送
        """
        self.target = target
        self.dry_run = dry_run
        self.stats = {"sent": 0, "failed": 0}
    
    def push(self, report: dict) -> bool:
        """推送信号到 Telegram"""
        try:
            msg = self._format_message(report)
            
            if self.dry_run:
                log.info("[DRY RUN] Would send:\n%s", msg)
                return True
            
            # 通过 OpenClaw CLI 发送
            result = subprocess.run(
                ["openclaw", "message", "send", 
                 "--channel", "telegram",
                 "--target", self.target,
                 "--message", msg],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                self.stats["sent"] += 1
                log.info("✅ Pushed to Telegram: %s", report.get("address", "?")[:16])
                return True
            else:
                self.stats["failed"] += 1
                log.error("❌ Push failed: %s", result.stderr)
                return False
                
        except Exception as e:
            self.stats["failed"] += 1
            log.error("❌ Push exception: %s", e)
            return False
    
    def _format_message(self, report: dict) -> str:
        """格式化为 Telegram 消息"""
        addr = report.get("address", "?")
        risk_score = report.get("risk_score", 0)
        risk_level = report.get("risk_level", "?")
        quality_score = report.get("quality_score", 0)
        push_reason = report.get("push_reason", "")
        findings = report.get("findings", [])
        validated_in_anvil = report.get("validated_in_anvil", False)
        local_repro_ready = report.get("local_repro_ready", False)
        manual_review = report.get("manual_security_review_required", False)
        priority_level = report.get("priority_level", "NORMAL")
        priority_reason = report.get("priority_reason", "")

        # 统计各级别问题
        critical = [f for f in findings if f.get("severity") == "critical"]
        high = [f for f in findings if f.get("severity") == "high"]
        medium = [f for f in findings if f.get("severity") == "medium"]

        lines = [
            "🚨 *BSC 高风险合约安全告警*",
            "",
            f"📍 地址: `{addr}`",
            f"📊 风险评分: *{risk_score}/100* ({risk_level})",
            f"⭐ 质量评分: *{quality_score}/100*",
            f"🎯 优先级: *{priority_level}*",
            f"💡 推送原因: {push_reason or priority_reason}",
            f"🧪 本地复现: {'YES' if local_repro_ready else 'NO'}",
            f"🔬 Anvil验证: {'YES' if validated_in_anvil else 'NO'}",
            f"👀 人工复核: {'YES' if manual_review else 'NO'}",
            "",
            f"⚠️ 发现问题: 🔴{len(critical)} 🟠{len(high)} 🟡{len(medium)}",
        ]
        
        # 列出关键问题
        if critical:
            lines.append("")
            lines.append("*🔴 严重漏洞:*")
            for f in critical[:3]:
                desc = f.get("description", "")[:80]
                lines.append(f"  • {desc}")
            if len(critical) > 3:
                lines.append(f"  • ... 还有 {len(critical)-3} 个")
        
        if high:
            lines.append("")
            lines.append("*🟠 高危问题:*")
            for f in high[:3]:
                desc = f.get("description", "")[:80]
                lines.append(f"  • {desc}")
            if len(high) > 3:
                lines.append(f"  • ... 还有 {len(high)-3} 个")
        
        # BSCScan 链接
        lines.append("")
        lines.append(f"🔗 [查看合约](https://bscscan.com/address/{addr})")
        
        return "\n".join(lines)
    
    def get_stats(self) -> dict:
        """获取推送统计"""
        return self.stats.copy()
