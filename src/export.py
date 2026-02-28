"""扫描结果导出"""
import csv
import io
from pathlib import Path
from src.db import Database


class Exporter:
    def __init__(self, db_path: str | None = None):
        self.db = Database(db_path) if db_path else Database()

    def to_csv(self, output: str = "data/scans.csv") -> str:
        """导出所有扫描结果为 CSV"""
        rows = self.db.get_leaderboard(limit=9999)
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["address", "risk_score", "risk_level", "findings_count", "scanned_at"])
            for r in rows:
                writer.writerow([
                    r.get("address", ""),
                    r.get("risk_score", 0),
                    r.get("risk_level", ""),
                    r.get("total_findings", 0),
                    r.get("scan_time", ""),
                ])
        return str(path)

    def to_html(self, output: str = "data/report.html") -> str:
        """导出为 HTML 报告"""
        rows = self.db.get_leaderboard(limit=9999)
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)

        level_colors = {"CRITICAL": "#dc3545", "HIGH": "#fd7e14", "MEDIUM": "#ffc107", "LOW": "#28a745", "SAFE": "#6c757d"}
        table_rows = ""
        for r in rows:
            lv = r.get("risk_level", "")
            color = level_colors.get(lv, "#333")
            table_rows += f"""<tr>
  <td><code>{r.get('address','')}</code></td>
  <td>{r.get('risk_score',0)}</td>
  <td style="color:{color};font-weight:bold">{lv}</td>
  <td>{r.get('total_findings',0)}</td>
  <td>{r.get('scan_time','')}</td>
</tr>\n"""

        html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>BSC Scanner Report</title>
<style>
body {{ font-family: -apple-system, sans-serif; margin: 2em; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
th {{ background: #f8f9fa; }}
tr:hover {{ background: #f5f5f5; }}
code {{ background: #eee; padding: 2px 4px; border-radius: 3px; font-size: 0.85em; }}
</style></head><body>
<h1>🔍 BSC 合约安全扫描报告</h1>
<p>共 {len(rows)} 条记录</p>
<table>
<tr><th>地址</th><th>评分</th><th>等级</th><th>发现数</th><th>扫描时间</th></tr>
{table_rows}</table></body></html>"""

        path.write_text(html, encoding="utf-8")
        return str(path)

    @staticmethod
    def to_telegram_msg(report: dict) -> str:
        """格式化为 Telegram 消息"""
        addr = report.get("address", "?")
        score = report.get("risk_score", 0)
        level = report.get("risk_level", "?")
        findings = report.get("findings", [])

        lines = [
            f"🔍 合约: `{addr}`",
            f"📊 风险: {score}/100 ({level})",
            f"⚠️ 发现 {len(findings)} 个问题",
        ]
        for f in findings[:5]:
            sev = f.get("severity", "?").upper()
            desc = f.get("description", "")[:60]
            lines.append(f"  [{sev}] {f.get('rule_id','?')}: {desc}")
        if len(findings) > 5:
            lines.append(f"  ... 还有 {len(findings)-5} 个")
        return "\n".join(lines)
