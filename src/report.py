"""报告生成 - JSON/Markdown 输出"""
import json
import logging
from datetime import datetime, timezone
from .config import Config

log = logging.getLogger(__name__)


class ReportGenerator:
    @staticmethod
    def generate(address: str, contract_info: dict, findings: list[dict]) -> dict:
        """生成结构化扫描报告"""
        # 统计
        severity_count = {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0}
        for f in findings:
            sev = f.get("severity", "informational")
            if sev in severity_count:
                severity_count[sev] += 1
        
        # 风险评分 (0-100, 越高越危险)
        risk_score = min(100, (
            severity_count["critical"] * 25 +
            severity_count["high"] * 15 +
            severity_count["medium"] * 5 +
            severity_count["low"] * 1
        ))
        
        report = {
            "scan_time": datetime.now(timezone.utc).isoformat(),
            "address": address,
            "contract_name": contract_info.get("name", "Unknown"),
            "compiler": contract_info.get("compiler", ""),
            "is_proxy": contract_info.get("proxy", "0") == "1",
            "risk_score": risk_score,
            "risk_level": ReportGenerator._risk_level(risk_score),
            "summary": severity_count,
            "total_findings": len(findings),
            "findings": findings,
        }
        return report
    
    @staticmethod
    def _risk_level(score: int) -> str:
        if score >= 75:
            return "CRITICAL"
        elif score >= 50:
            return "HIGH"
        elif score >= 25:
            return "MEDIUM"
        elif score > 0:
            return "LOW"
        return "SAFE"
    
    @staticmethod
    def to_markdown(report: dict) -> str:
        """转 Markdown 格式"""
        lines = []
        lines.append(f"# 🔍 BSC 合约安全扫描报告")
        lines.append(f"")
        lines.append(f"- 地址: `{report['address']}`")
        lines.append(f"- 合约: {report['contract_name']}")
        lines.append(f"- 编译器: {report['compiler']}")
        lines.append(f"- 代理合约: {'是' if report['is_proxy'] else '否'}")
        lines.append(f"- 扫描时间: {report['scan_time']}")
        lines.append(f"")
        lines.append(f"## 风险评估")
        lines.append(f"- 风险评分: **{report['risk_score']}/100**")
        lines.append(f"- 风险等级: **{report['risk_level']}**")
        lines.append(f"- 发现总数: {report['total_findings']}")
        
        s = report["summary"]
        lines.append(f"  - 🔴 Critical: {s['critical']}")
        lines.append(f"  - 🟠 High: {s['high']}")
        lines.append(f"  - 🟡 Medium: {s['medium']}")
        lines.append(f"  - 🔵 Low: {s['low']}")
        lines.append(f"  - ⚪ Info: {s['informational']}")
        
        if report["findings"]:
            lines.append(f"")
            lines.append(f"## 详细发现")
            for i, f in enumerate(report["findings"], 1):
                sev_icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵"}.get(f["severity"], "⚪")
                lines.append(f"")
                lines.append(f"### {i}. {sev_icon} [{f['severity'].upper()}] {f['rule_id']}")
                lines.append(f"- {f['description']}")
                if f.get("line"):
                    lines.append(f"- 位置: {f['line']}")
                if f.get("code"):
                    lines.append(f"- 代码: `{f['code'][:100]}`")
                if f.get("recommendation"):
                    lines.append(f"- 建议: {f['recommendation']}")
        
        return "\n".join(lines)
    
    @staticmethod
    def to_json(report: dict) -> str:
        return json.dumps(report, indent=2, ensure_ascii=False)
