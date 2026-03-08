"""SQLite 存储 - 扫描结果持久化"""
import json
import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from pydantic import ValidationError

from .config import Config
from .schemas import ScanReportModel, LatestScanModel

log = logging.getLogger(__name__)


class Database:
    def __init__(self, db_path=None):
        self.db_path = str(db_path or Config.DB_PATH)
        self._init_db()

    def _rescan_queue_path(self) -> Path:
        return Path(self.db_path).resolve().parent / "rescan_queue.txt"

    def queue_rescan(self, address: str, reason: str) -> None:
        """将地址加入增量重扫队列。"""
        normalized = (address or "").strip().lower()
        if not normalized:
            return
        queue_path = self._rescan_queue_path()
        queue_path.parent.mkdir(parents=True, exist_ok=True)
        existing: list[str] = []
        if queue_path.exists():
            existing = [line.strip().lower() for line in queue_path.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip()]
        if normalized not in existing:
            existing.append(normalized)
            queue_path.write_text("\n".join(existing), encoding="utf-8")
        log.warning("queued rescan for %s: %s", normalized, reason)
    
    def _init_db(self):
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS scans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    address TEXT NOT NULL,
                    contract_name TEXT,
                    risk_score INTEGER,
                    risk_level TEXT,
                    total_findings INTEGER,
                    critical_count INTEGER DEFAULT 0,
                    high_count INTEGER DEFAULT 0,
                    medium_count INTEGER DEFAULT 0,
                    report_json TEXT,
                    scan_time TEXT NOT NULL,
                    created_at TEXT DEFAULT (datetime('now'))
                );
                CREATE INDEX IF NOT EXISTS idx_scans_address ON scans(address);
                CREATE INDEX IF NOT EXISTS idx_scans_risk ON scans(risk_score DESC);
                
                CREATE TABLE IF NOT EXISTS findings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scan_id INTEGER REFERENCES scans(id),
                    rule_id TEXT,
                    severity TEXT,
                    description TEXT,
                    line TEXT,
                    code TEXT,
                    recommendation TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_findings_scan ON findings(scan_id);
                CREATE INDEX IF NOT EXISTS idx_findings_severity ON findings(severity);
                
                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    finding_rule_id TEXT,
                    is_false_positive INTEGER DEFAULT 0,
                    note TEXT,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS observed_contracts (
                    address TEXT PRIMARY KEY,
                    first_seen_block INTEGER,
                    balance_wei TEXT,
                    is_opensource INTEGER DEFAULT 0,
                    source_code_saved INTEGER DEFAULT 0,
                    bytecode_saved INTEGER DEFAULT 0,
                    source_type TEXT DEFAULT 'unknown',
                    scan_status TEXT DEFAULT 'queued',
                    metadata_json TEXT,
                    observed_at TEXT DEFAULT (datetime('now'))
                );
                CREATE INDEX IF NOT EXISTS idx_observed_contracts_block ON observed_contracts(first_seen_block DESC);
                CREATE INDEX IF NOT EXISTS idx_observed_contracts_status ON observed_contracts(scan_status, observed_at DESC);
            """)
    
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        conn.row_factory = sqlite3.Row
        return conn
    
    def save_scan(self, report: dict) -> int:
        """保存扫描报告，返回 scan_id。

        约定：`scans` 表保留完整 report_json 用于归档/兼容；
        仪表盘和生命周期展示优先读取 `observed_contracts.metadata.latest_scan`。
        """
        try:
            normalized = ScanReportModel.model_validate(report or {}).normalized_dump()
        except ValidationError as exc:
            address = (report or {}).get("address", "") if isinstance(report, dict) else ""
            self.queue_rescan(address, f"save_scan schema reject: {exc}")
            raise
        address = normalized["address"]
        s = normalized.get("summary") or {}
        scan_time = normalized["scan_time"]
        contract_name = normalized.get("contract_name", "")
        with self._conn() as conn:
            cur = conn.execute(
                """INSERT INTO scans 
                   (address, contract_name, risk_score, risk_level, total_findings,
                    critical_count, high_count, medium_count, report_json, scan_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (address, contract_name,
                 normalized.get("risk_score", 0), normalized.get("risk_level", "UNKNOWN"), normalized.get("total_findings", 0),
                 s.get("critical", 0), s.get("high", 0), s.get("medium", 0),
                 json.dumps(normalized, ensure_ascii=False), scan_time)
            )
            scan_id = cur.lastrowid
            normalized["scan_id"] = scan_id
            for f in normalized.get("findings", []):
                finding = f or {}
                conn.execute(
                    """INSERT INTO findings 
                       (scan_id, rule_id, severity, description, line, code, recommendation)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (scan_id, finding.get("rule_id", "unknown"), finding.get("severity", "unknown"), finding.get("description", ""),
                     str(finding.get("line", "")), finding.get("code", ""), finding.get("recommendation", ""))
                )

            return scan_id
    
    def get_leaderboard(self, limit=20) -> list[dict]:
        """风险排行榜"""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT address, contract_name, risk_score, risk_level, 
                          total_findings, critical_count, high_count, scan_time
                   FROM scans ORDER BY risk_score DESC LIMIT ?""", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]
    
    def get_scan_by_address(self, address: str) -> dict | None:
        """获取某地址的最新扫描记录。

        兼容接口：供归档/历史访问路径使用；主展示链路不应依赖此方法。
        """
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM scans WHERE address = ? ORDER BY created_at DESC LIMIT 1",
                (address,)
            ).fetchone()
            return dict(row) if row else None

    def get_scan_history(self, address: str) -> list[dict]:
        """获取某地址的扫描历史"""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM scans WHERE address = ? ORDER BY created_at DESC",
                (address,)
            ).fetchall()
            return [dict(r) for r in rows]
    
    def add_feedback(self, rule_id: str, is_false_positive: bool, note: str = ""):
        """添加反馈（用于 AI 迭代）"""
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO feedback (finding_rule_id, is_false_positive, note) VALUES (?, ?, ?)",
                (rule_id, int(is_false_positive), note)
            )
    
    def get_false_positive_rules(self) -> list[str]:
        """获取高误报规则（用于过滤）"""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT finding_rule_id, COUNT(*) as cnt,
                          SUM(is_false_positive) as fp_cnt
                   FROM feedback GROUP BY finding_rule_id
                   HAVING fp_cnt * 1.0 / cnt > 0.5 AND cnt >= 3"""
            ).fetchall()
            return [r["finding_rule_id"] for r in rows]
    
    def get_scanned_addresses(self) -> list[str]:
        """获取所有已扫描地址（用于断点续传）"""
        with self._conn() as conn:
            rows = conn.execute("SELECT DISTINCT address FROM scans").fetchall()
            return [r["address"] for r in rows]
    
    def get_stats(self) -> dict:
        """仪表盘统计数据。

        `risk_distribution` 是当前主字段；`risk_dist` 仅为兼容旧调用方保留。
        """
        with self._conn() as conn:
            total = conn.execute("SELECT COUNT(*) FROM scans").fetchone()[0]
            high_risk = conn.execute(
                "SELECT COUNT(*) FROM scans WHERE risk_score >= 50"
            ).fetchone()[0]
            avg_risk = conn.execute(
                "SELECT COALESCE(AVG(risk_score), 0) FROM scans"
            ).fetchone()[0]
            today_scans = conn.execute(
                "SELECT COUNT(*) FROM scans WHERE DATE(scan_time) = DATE('now', 'localtime')"
            ).fetchone()[0]
            
            row = conn.execute("""
                SELECT 
                    COALESCE(SUM(CASE WHEN risk_score >= 75 THEN 1 ELSE 0 END), 0) as critical,
                    COALESCE(SUM(CASE WHEN risk_score >= 50 AND risk_score < 75 THEN 1 ELSE 0 END), 0) as high,
                    COALESCE(SUM(CASE WHEN risk_score >= 25 AND risk_score < 50 THEN 1 ELSE 0 END), 0) as medium,
                    COALESCE(SUM(CASE WHEN risk_score > 0 AND risk_score < 25 THEN 1 ELSE 0 END), 0) as low,
                    COALESCE(SUM(CASE WHEN risk_score = 0 THEN 1 ELSE 0 END), 0) as safe
                FROM scans
            """).fetchone()
            
            from datetime import datetime, timedelta
            seven_days_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
            trend = conn.execute("""
                SELECT DATE(scan_time) as date, COUNT(*) as count
                FROM scans WHERE scan_time >= ?
                GROUP BY DATE(scan_time) ORDER BY date
            """, (seven_days_ago,)).fetchall()
        
        return {
            "total": total,
            "high_risk": high_risk,
            "avg_risk": round(avg_risk, 1),
            "today_scans": today_scans,
            "risk_dist": {
                "critical": row["critical"], "high": row["high"],
                "medium": row["medium"], "low": row["low"], "safe": row["safe"],
            },
            "risk_distribution": {
                "critical": row["critical"], "high": row["high"],
                "medium": row["medium"], "low": row["low"], "safe": row["safe"],
            },
            "trend": [{"date": r["date"], "count": r["count"]} for r in trend],
        }
    
    def get_recent_scans(self, limit: int = 10) -> list[dict]:
        """获取最近扫描记录"""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT address, contract_name as name, risk_score, 
                   datetime(scan_time) as scanned_at 
                   FROM scans 
                   ORDER BY scan_time DESC 
                   LIMIT ?""",
                (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    def save_observed_contract(
        self,
        address: str,
        first_seen_block: int,
        balance_wei: int,
        is_opensource: bool,
        source_code_saved: bool,
        bytecode_saved: bool,
        source_type: str,
        scan_status: str = "queued",
        metadata: dict | None = None,
    ) -> None:
        """保存监听到的新合约原始记录"""
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO observed_contracts
                   (address, first_seen_block, balance_wei, is_opensource,
                    source_code_saved, bytecode_saved, source_type, scan_status, metadata_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(address) DO UPDATE SET
                     first_seen_block=excluded.first_seen_block,
                     balance_wei=excluded.balance_wei,
                     is_opensource=excluded.is_opensource,
                     source_code_saved=excluded.source_code_saved,
                     bytecode_saved=excluded.bytecode_saved,
                     source_type=excluded.source_type,
                     scan_status=excluded.scan_status,
                     metadata_json=excluded.metadata_json
                """,
                (
                    address,
                    first_seen_block,
                    str(balance_wei),
                    int(is_opensource),
                    int(source_code_saved),
                    int(bytecode_saved),
                    source_type,
                    scan_status,
                    json.dumps(metadata or {}, ensure_ascii=False),
                ),
            )

    def get_observed_contract(self, address: str) -> dict | None:
        """获取单个观测合约及其元数据。"""
        with self._conn() as conn:
            row = conn.execute(
                """SELECT address, first_seen_block, balance_wei, is_opensource,
                          source_code_saved, bytecode_saved, source_type, scan_status,
                          observed_at, metadata_json
                   FROM observed_contracts
                   WHERE address = ?
                   LIMIT 1""",
                (address,),
            ).fetchone()
            if not row:
                return None
            item = dict(row)
            try:
                item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
            except Exception:
                item["metadata"] = {}
            return item

    def get_recent_observed_contracts(self, limit: int = 20) -> list[dict]:
        """获取最近监听到的新合约"""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT address, first_seen_block, balance_wei, is_opensource,
                          source_code_saved, bytecode_saved, source_type, scan_status,
                          observed_at, metadata_json
                   FROM observed_contracts
                   ORDER BY observed_at DESC
                   LIMIT ?""",
                (limit,),
            ).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                try:
                    item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
                except Exception:
                    item["metadata"] = {}
                result.append(item)
            return result

    def get_observed_contracts_stats(self) -> dict:
        """获取监听合约统计"""
        with self._conn() as conn:
            total = conn.execute("SELECT COUNT(*) FROM observed_contracts").fetchone()[0]
            collected = conn.execute(
                "SELECT COUNT(*) FROM observed_contracts WHERE scan_status = 'collected'"
            ).fetchone()[0]
            scanned = conn.execute(
                "SELECT COUNT(*) FROM observed_contracts WHERE scan_status = 'scanned'"
            ).fetchone()[0]
            opensource = conn.execute(
                "SELECT COUNT(*) FROM observed_contracts WHERE is_opensource = 1"
            ).fetchone()[0]
            
            # 按类别统计（从 metadata_json 提取）
            category_rows = conn.execute("""
                SELECT 
                    json_extract(metadata_json, '$.broad_category') as category,
                    COUNT(*) as count
                FROM observed_contracts
                WHERE json_extract(metadata_json, '$.broad_category') IS NOT NULL
                GROUP BY category
            """).fetchall()
            
            by_category = {row['category']: row['count'] for row in category_rows}
            
            return {
                'total': total,
                'collected': collected,
                'scanned': scanned,
                'pending': collected,
                'opensource': opensource,
                'closed_source': total - opensource,
                'by_category': by_category,
            }

    def get_contracts_by_category(self, category: str, limit: int = 100) -> list[dict]:
        """按类别获取合约"""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT address, first_seen_block, balance_wei, is_opensource,
                          scan_status, observed_at, metadata_json
                   FROM observed_contracts
                   WHERE json_extract(metadata_json, '$.broad_category') = ?
                   ORDER BY observed_at DESC
                   LIMIT ?""",
                (category, limit),
            ).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                try:
                    item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
                except Exception:
                    item["metadata"] = {}
                result.append(item)
            return result

    def get_recent_observed_by_status(self, scan_status: str, limit: int = 50) -> list[dict]:
        """按状态获取最近观测到的合约"""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT address, first_seen_block, balance_wei, is_opensource,
                          source_code_saved, bytecode_saved, source_type, scan_status,
                          observed_at, metadata_json
                   FROM observed_contracts
                   WHERE scan_status = ?
                   ORDER BY observed_at DESC
                   LIMIT ?""",
                (scan_status, limit),
            ).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                try:
                    item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
                except Exception:
                    item["metadata"] = {}
                result.append(item)
            return result

    def update_observed_contract_scan_result(self, address: str, scan_status: str, scan_result: dict | None = None) -> None:
        """更新观测合约的扫描结果摘要"""
        normalized_address = (address or "").strip().lower()
        with self._conn() as conn:
            row = conn.execute(
                "SELECT metadata_json FROM observed_contracts WHERE address = ?",
                (normalized_address,),
            ).fetchone()
            metadata = {}
            if row:
                try:
                    metadata = json.loads(row["metadata_json"] or "{}")
                except Exception:
                    metadata = {}
            result_payload = scan_result or {}
            if result_payload:
                try:
                    normalized = ScanReportModel.model_validate(result_payload).normalized_dump()
                except ValidationError as exc:
                    self.queue_rescan(normalized_address, f"latest_scan schema reject: {exc}")
                    metadata["latest_scan_invalid"] = {
                        "reason": str(exc),
                        "updated_at": datetime.now(timezone.utc).isoformat(),
                    }
                else:
                    latest_scan = LatestScanModel.from_scan_result(normalized, metadata).model_dump(mode="python")
                    metadata["latest_scan"] = latest_scan
                    metadata["contract_name"] = latest_scan.get("contract_name", metadata.get("contract_name", ""))
                    metadata["priority"] = latest_scan.get("priority_level", metadata.get("priority", "NORMAL"))
                    metadata["priority_reason"] = latest_scan.get("priority_reason", metadata.get("priority_reason", ""))
                    metadata["monitor_context"] = {
                        **(metadata.get("monitor_context") or {}),
                        "priority": latest_scan.get("priority_level", metadata.get("priority", "NORMAL")),
                        "reason": latest_scan.get("priority_reason", metadata.get("priority_reason", "")),
                    }
                    metadata["lifecycle_state"] = metadata.get("lifecycle_state") or "source-ready"
                    metadata.pop("latest_scan_invalid", None)
            conn.execute(
                """UPDATE observed_contracts
                   SET scan_status = ?, metadata_json = ?
                   WHERE address = ?""",
                (scan_status, json.dumps(metadata, ensure_ascii=False), normalized_address),
            )

    def get_pending_source_contracts(self, limit: int = 50) -> list[dict]:
        """获取待源码回查合约"""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT address, first_seen_block, balance_wei, is_opensource,
                          source_code_saved, bytecode_saved, source_type, scan_status,
                          observed_at, metadata_json
                   FROM observed_contracts
                   WHERE is_opensource = 0
                     AND json_extract(metadata_json, '$.lifecycle_state') = 'pending-source'
                   ORDER BY observed_at DESC
                   LIMIT ?""",
                (limit,),
            ).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                try:
                    item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
                except Exception:
                    item["metadata"] = {}
                result.append(item)
            return result

    def get_due_source_rechecks(self, limit: int = 50) -> list[dict]:
        """获取已到期的源码回查任务。"""
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT address, first_seen_block, balance_wei, is_opensource,
                          source_code_saved, bytecode_saved, source_type, scan_status,
                          observed_at, metadata_json
                   FROM observed_contracts
                   WHERE is_opensource = 0
                     AND json_extract(metadata_json, '$.lifecycle_state') = 'pending-source'
                     AND COALESCE(json_extract(metadata_json, '$.source_recheck_pending'), 1) = 1
                     AND COALESCE(json_extract(metadata_json, '$.source_recheck_next_due_at'), observed_at) <= ?
                   ORDER BY COALESCE(json_extract(metadata_json, '$.source_recheck_next_due_at'), observed_at) ASC
                   LIMIT ?""",
                (now_iso, limit),
            ).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                try:
                    item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
                except Exception:
                    item["metadata"] = {}
                result.append(item)
            return result

    def update_observed_contract_source_state(
        self,
        address: str,
        *,
        is_opensource: bool,
        source_code_saved: bool,
        bytecode_saved: bool,
        source_type: str,
        scan_status: str | None = None,
        metadata_patch: dict | None = None,
    ) -> None:
        """更新源码生命周期状态与元数据。"""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT metadata_json, scan_status FROM observed_contracts WHERE address = ?",
                (address,),
            ).fetchone()
            metadata = {}
            current_status = scan_status or "collected"
            if row:
                current_status = scan_status or row["scan_status"]
                try:
                    metadata = json.loads(row["metadata_json"] or "{}")
                except Exception:
                    metadata = {}
            metadata.update(metadata_patch or {})
            conn.execute(
                """UPDATE observed_contracts
                   SET is_opensource = ?,
                       source_code_saved = ?,
                       bytecode_saved = ?,
                       source_type = ?,
                       scan_status = ?,
                       metadata_json = ?
                   WHERE address = ?""",
                (
                    int(is_opensource),
                    int(source_code_saved),
                    int(bytecode_saved),
                    source_type,
                    current_status,
                    json.dumps(metadata, ensure_ascii=False),
                    address,
                ),
            )

    def get_top_priority_contracts(self, limit: int = 20) -> list[dict]:
        """获取高优先级合约"""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT address, first_seen_block, balance_wei, is_opensource,
                          scan_status, observed_at, metadata_json
                   FROM observed_contracts
                   WHERE json_extract(metadata_json, '$.priority') = 'TOP_PRIORITY'
                   ORDER BY observed_at DESC
                   LIMIT ?""",
                (limit,),
            ).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                try:
                    item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
                except Exception:
                    item["metadata"] = {}
                result.append(item)
            return result

    def get_lifecycle_stats(self) -> dict:
        """获取生命周期与优先级统计"""
        with self._conn() as conn:
            pending_source = conn.execute(
                """SELECT COUNT(*) FROM observed_contracts
                   WHERE json_extract(metadata_json, '$.lifecycle_state') = 'pending-source'"""
            ).fetchone()[0]
            source_ready = conn.execute(
                """SELECT COUNT(*) FROM observed_contracts
                   WHERE json_extract(metadata_json, '$.lifecycle_state') = 'source-ready'"""
            ).fetchone()[0]
            source_ready_unscanned = conn.execute(
                """SELECT COUNT(*) FROM observed_contracts
                   WHERE json_extract(metadata_json, '$.lifecycle_state') = 'source-ready'
                     AND scan_status != 'scanned'"""
            ).fetchone()[0]
            source_ready_scanned = conn.execute(
                """SELECT COUNT(*) FROM observed_contracts
                   WHERE json_extract(metadata_json, '$.lifecycle_state') = 'source-ready'
                     AND scan_status = 'scanned'"""
            ).fetchone()[0]
            top_priority = conn.execute(
                """SELECT COUNT(*) FROM observed_contracts
                   WHERE json_extract(metadata_json, '$.priority') = 'TOP_PRIORITY'"""
            ).fetchone()[0]
            return {
                'pending_source': pending_source,
                'source_ready': source_ready,
                'source_ready_unscanned': source_ready_unscanned,
                'source_ready_scanned': source_ready_scanned,
                'top_priority': top_priority,
            }
