"""风险告警管理"""
from datetime import datetime, timezone


class AlertManager:
    def __init__(self, threshold: int = 70):
        self.threshold = threshold
        self.alerts: list[dict] = []

    def check(self, report: dict) -> dict | None:
        """检查报告是否需要告警，返回告警信息或 None"""
        score = report.get("risk_score", 0)
        if score < self.threshold:
            return None

        critical = [f for f in report.get("findings", []) if f.get("severity") in ("critical", "high")]
        alert = {
            "address": report.get("address", ""),
            "risk_score": score,
            "risk_level": report.get("risk_level", "UNKNOWN"),
            "critical_findings": [f.get("description", "") for f in critical[:5]],
            "alert_time": datetime.now(timezone.utc).isoformat(),
            "message": self._format_message(report, critical),
        }
        self.alerts.append(alert)
        return alert

    def get_recent(self, limit: int = 20) -> list[dict]:
        """获取最近的告警"""
        return self.alerts[-limit:]

    def summary(self) -> str:
        """告警摘要"""
        if not self.alerts:
            return "共 0 个告警"
        levels = {}
        for a in self.alerts:
            lv = a.get("risk_level", "UNKNOWN")
            levels[lv] = levels.get(lv, 0) + 1
        parts = [f"{k}: {v}" for k, v in sorted(levels.items())]
        return f"共 {len(self.alerts)} 个告警，{', '.join(parts)}"

    @staticmethod
    def _format_message(report: dict, critical: list[dict]) -> str:
        addr = report.get("address", "?")
        score = report.get("risk_score", 0)
        level = report.get("risk_level", "?")
        n = len(report.get("findings", []))
        msg = f"⚠️ 高风险合约: {addr}\n风险: {score}/100 ({level}), {n} 个问题"
        if critical:
            msg += "\n关键发现:"
            for f in critical[:3]:
                msg += f"\n  - {f.get('description', '')[:80]}"
        return msg
