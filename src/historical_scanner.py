"""
历史合约扫描系统 - 完整实现
"""

import argparse
import json
import logging
import requests
import sqlite3
import struct
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent


class BSCScanAPI:
    """BSCScan API 客户端"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or "YourApiKeyToken"  # 需要配置
        self.base_url = "https://api.bscscan.com/api"
        self.session = requests.Session()
    
    def get_contract_creation_list(
        self,
        start_block: int,
        end_block: int,
        page: int = 1,
        offset: int = 10000
    ) -> List[Dict]:
        """获取合约创建列表"""
        params = {
            "module": "account",
            "action": "txlist",
            "address": "0x0000000000000000000000000000000000000000",  # 合约创建
            "startblock": start_block,
            "endblock": end_block,
            "page": page,
            "offset": offset,
            "sort": "asc",
            "apikey": self.api_key
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=30)
            data = response.json()
            
            if data["status"] == "1":
                return data["result"]
            else:
                logger.warning(f"BSCScan API 错误: {data.get('message')}")
                return []
        
        except Exception as e:
            logger.error(f"BSCScan API 请求失败: {e}")
            return []
    
    def get_contract_balance(self, address: str) -> int:
        """获取合约余额"""
        params = {
            "module": "account",
            "action": "balance",
            "address": address,
            "tag": "latest",
            "apikey": self.api_key
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            data = response.json()
            
            if data["status"] == "1":
                return int(data["result"])
            return 0
        
        except Exception as e:
            logger.debug(f"获取余额失败: {e}")
            return 0
    
    def get_latest_block(self) -> int:
        """获取最新区块号"""
        params = {
            "module": "proxy",
            "action": "eth_blockNumber",
            "apikey": self.api_key
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            data = response.json()
            
            if "result" in data:
                return int(data["result"], 16)
            return 0
        
        except Exception as e:
            logger.error(f"获取最新区块失败: {e}")
            return 0


class CompressedDatabase:
    """压缩存储数据库"""
    
    def __init__(self, db_path: str = "data/historical_contracts.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建压缩存储表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS contracts (
                address BLOB PRIMARY KEY,      -- 20 bytes
                balance INTEGER,                -- 8 bytes (wei)
                contract_type INTEGER,          -- 1 byte
                timestamp INTEGER,              -- 4 bytes (unix)
                scanned INTEGER DEFAULT 0,      -- 是否已扫描
                scan_result TEXT,               -- 扫描结果 (JSON)
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_contracts_balance 
            ON contracts(balance DESC)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_contracts_scanned 
            ON contracts(scanned, balance DESC)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_contracts_timestamp 
            ON contracts(timestamp DESC)
        """)
        
        conn.commit()
        conn.close()
        
        logger.info(f"✅ 数据库初始化完成: {self.db_path}")
    
    def add(self, address: str, balance: int, contract_type: int = 0, timestamp: int = None):
        """添加合约记录"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 转换地址为 bytes
        address_bytes = bytes.fromhex(address[2:] if address.startswith('0x') else address)
        
        # 时间戳
        if timestamp is None:
            timestamp = int(time.time())
        
        try:
            cursor.execute("""
                INSERT OR IGNORE INTO contracts (address, balance, contract_type, timestamp)
                VALUES (?, ?, ?, ?)
            """, (address_bytes, balance, contract_type, timestamp))
            
            conn.commit()
        except Exception as e:
            logger.error(f"添加记录失败: {e}")
        finally:
            conn.close()
    
    def get_unscanned(self, limit: int = 1000, min_balance: int = 0) -> List[Dict]:
        """获取未扫描的合约"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT address, balance, contract_type, timestamp
            FROM contracts
            WHERE scanned = 0 AND balance >= ?
            ORDER BY balance DESC
            LIMIT ?
        """, (min_balance, limit))
        
        results = []
        for row in cursor.fetchall():
            address_hex = "0x" + row[0].hex()
            results.append({
                "address": address_hex,
                "balance": row[1],
                "contract_type": row[2],
                "timestamp": row[3]
            })
        
        conn.close()
        return results
    
    def mark_scanned(self, address: str, scan_result: str = None):
        """标记为已扫描"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        address_bytes = bytes.fromhex(address[2:] if address.startswith('0x') else address)
        
        cursor.execute("""
            UPDATE contracts
            SET scanned = 1, scan_result = ?
            WHERE address = ?
        """, (scan_result, address_bytes))
        
        conn.commit()
        conn.close()
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 总数
        cursor.execute("SELECT COUNT(*) FROM contracts")
        total = cursor.fetchone()[0]
        
        # 已扫描
        cursor.execute("SELECT COUNT(*) FROM contracts WHERE scanned = 1")
        scanned = cursor.fetchone()[0]
        
        # 高价值 (>= 1 BNB)
        cursor.execute("SELECT COUNT(*) FROM contracts WHERE balance >= ?", (10**18,))
        high_value = cursor.fetchone()[0]
        
        # 数据库大小
        db_size = self.db_path.stat().st_size / 1024 / 1024  # MB
        
        conn.close()
        
        return {
            "total": total,
            "scanned": scanned,
            "unscanned": total - scanned,
            "high_value": high_value,
            "db_size_mb": db_size
        }


class HistoricalScanner:
    """历史合约扫描器"""
    
    def __init__(self, api_key: str = None):
        self.bscscan = BSCScanAPI(api_key)
        self.db = CompressedDatabase()
        self.scanner = None  # 延迟加载
    
    def _init_scanner(self):
        """初始化扫描器"""
        if not self.scanner:
            from src.scanner import Scanner
            self.scanner = Scanner()
    
    def index_by_date_range(
        self,
        start_date: str,  # "2024-01-01"
        end_date: str,    # "2024-12-31"
        min_value_bnb: float = 0.0
    ):
        """按日期范围索引合约"""
        logger.info(f"📅 索引日期范围: {start_date} 到 {end_date}")
        logger.info(f"💰 最小价值: {min_value_bnb} BNB")
        
        # 转换日期为区块号 (简化版：假设每 3 秒一个区块)
        # 实际应该调用 BSCScan API 获取准确区块号
        start_block = self._date_to_block(start_date)
        end_block = self._date_to_block(end_date)
        
        logger.info(f"📦 区块范围: {start_block} 到 {end_block}")
        
        return self.index_by_block_range(start_block, end_block, min_value_bnb)
    
    def index_by_block_range(
        self,
        start_block: int,
        end_block: int,
        min_value_bnb: float = 0.0
    ):
        """按区块范围索引合约"""
        logger.info(f"🔍 开始索引区块 {start_block} 到 {end_block}")
        
        min_value_wei = int(min_value_bnb * 10**18)
        
        indexed_count = 0
        filtered_count = 0
        
        # 分批处理 (每次 10000 个区块)
        batch_size = 10000
        
        for batch_start in range(start_block, end_block, batch_size):
            batch_end = min(batch_start + batch_size, end_block)
            
            logger.info(f"  处理区块 {batch_start} 到 {batch_end}")
            
            # 获取合约创建交易
            txs = self.bscscan.get_contract_creation_list(batch_start, batch_end)
            
            for tx in txs:
                # 提取合约地址
                contract_address = tx.get("contractAddress")
                if not contract_address:
                    continue
                
                # 获取余额
                balance = self.bscscan.get_contract_balance(contract_address)
                
                # 过滤低价值合约
                if balance < min_value_wei:
                    filtered_count += 1
                    continue
                
                # 添加到数据库
                timestamp = int(tx.get("timeStamp", 0))
                self.db.add(contract_address, balance, timestamp=timestamp)
                
                indexed_count += 1
                
                if indexed_count % 100 == 0:
                    logger.info(f"    已索引 {indexed_count} 个合约")
            
            # 避免 API 限流
            time.sleep(0.2)
        
        logger.info(f"✅ 索引完成:")
        logger.info(f"  - 索引合约: {indexed_count}")
        logger.info(f"  - 过滤合约: {filtered_count}")
        
        return indexed_count
    
    def scan_historical(
        self,
        limit: int = 1000,
        min_value_bnb: float = 0.0,
        use_ai: bool = False
    ):
        """批量扫描历史合约"""
        self._init_scanner()
        
        logger.info(f"🔍 开始批量扫描 (限制 {limit} 个)")
        
        min_value_wei = int(min_value_bnb * 10**18)
        
        # 获取未扫描的合约
        contracts = self.db.get_unscanned(limit, min_value_wei)
        
        if not contracts:
            logger.info("✅ 没有待扫描的合约")
            return []
        
        logger.info(f"📋 待扫描: {len(contracts)} 个合约")
        
        results = []
        
        for idx, contract in enumerate(contracts, 1):
            address = contract["address"]
            balance_bnb = contract["balance"] / 10**18
            
            logger.info(f"[{idx}/{len(contracts)}] 扫描 {address} (余额: {balance_bnb:.4f} BNB)")
            
            try:
                # 扫描
                result = self.scanner.scan(address, use_ai=use_ai)
                
                # 保存结果
                scan_result = json.dumps({
                    "risk_score": result.get("risk_score"),
                    "risk_level": result.get("risk_level"),
                    "total_findings": result.get("total_findings")
                })
                
                self.db.mark_scanned(address, scan_result)
                
                results.append(result)
                
                logger.info(f"  ✅ 风险: {result['risk_level']} ({result['risk_score']})")
            
            except Exception as e:
                logger.error(f"  ❌ 扫描失败: {e}")
                self.db.mark_scanned(address, json.dumps({"error": str(e)}))
        
        logger.info(f"✅ 批量扫描完成: {len(results)} 个合约")
        
        return results

    def rescan_addresses(
        self,
        addresses: List[str],
        *,
        use_ai: bool = True,
        limit: int | None = None,
    ) -> list[dict]:
        """按地址执行增量重扫，用于修复脏 report_json / latest_scan。"""
        self._init_scanner()
        cleaned = [addr.strip().lower() for addr in addresses if addr and addr.strip()]
        if limit is not None:
            cleaned = cleaned[:limit]
        if not cleaned:
            logger.info("✅ 没有待重扫地址")
            return []

        results: list[dict] = []
        for idx, address in enumerate(cleaned, 1):
            logger.info("[rescan %d/%d] %s", idx, len(cleaned), address)
            try:
                result = self.scanner.scan(address, use_ai=use_ai, save=True)
                results.append(result)
                logger.info(
                    "  ✅ repaired risk=%s findings=%s",
                    result.get("risk_score", 0),
                    result.get("total_findings", 0),
                )
            except Exception as exc:
                logger.error("  ❌ rescan failed for %s: %s", address, exc)
        return results

    def rescan_from_file(self, queue_file: str | Path, *, use_ai: bool = True, limit: int | None = None) -> list[dict]:
        """从地址队列文件增量重扫。"""
        queue_path = Path(queue_file)
        if not queue_path.is_absolute():
            queue_path = (ROOT / queue_path).resolve()
        if not queue_path.exists():
            logger.warning("rescan queue missing: %s", queue_path)
            return []
        addresses = queue_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        results = self.rescan_addresses(addresses, use_ai=use_ai, limit=limit)
        if results:
            repaired = {item.get("address", "").strip().lower() for item in results if item.get("address")}
            remaining = [addr for addr in addresses if addr.strip().lower() not in repaired]
            queue_path.write_text("\n".join(remaining), encoding="utf-8")
        return results
    
    def _date_to_block(self, date_str: str) -> int:
        """日期转区块号 (简化版)"""
        # BSC 创世区块: 2020-09-01, 区块号 0
        genesis_date = datetime(2020, 9, 1)
        target_date = datetime.strptime(date_str, "%Y-%m-%d")
        
        # 计算天数差
        days_diff = (target_date - genesis_date).days
        
        # 假设每天 28800 个区块 (3 秒/块)
        blocks_per_day = 28800
        
        return days_diff * blocks_per_day
    
    def print_stats(self):
        """打印统计信息"""
        stats = self.db.get_stats()
        
        print("\n" + "="*60)
        print("📊 历史合约统计")
        print("="*60)
        print(f"总合约数: {stats['total']:,}")
        print(f"已扫描: {stats['scanned']:,}")
        print(f"未扫描: {stats['unscanned']:,}")
        print(f"高价值 (>= 1 BNB): {stats['high_value']:,}")
        print(f"数据库大小: {stats['db_size_mb']:.2f} MB")
        print("="*60)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="历史合约扫描器")
    parser.add_argument("--index", action="store_true", help="索引历史合约")
    parser.add_argument("--scan", action="store_true", help="扫描历史合约")
    parser.add_argument("--stats", action="store_true", help="显示统计")
    parser.add_argument("--rescan-queue", help="对队列文件中的地址执行增量重扫")
    parser.add_argument("--start-date", default="2024-01-01", help="开始日期")
    parser.add_argument("--end-date", default="2024-12-31", help="结束日期")
    parser.add_argument("--min-value", type=float, default=0.0, help="最小价值 (BNB)")
    parser.add_argument("--limit", type=int, default=1000, help="扫描数量")
    parser.add_argument("--api-key", help="BSCScan API Key")
    parser.add_argument("--use-ai", action="store_true", help="重扫/历史扫描时启用 AI 审计")
    
    args = parser.parse_args()
    
    scanner = HistoricalScanner(api_key=args.api_key)
    
    if args.index:
        scanner.index_by_date_range(
            args.start_date,
            args.end_date,
            args.min_value
        )
    
    if args.scan:
        scanner.scan_historical(
            limit=args.limit,
            min_value_bnb=args.min_value,
            use_ai=args.use_ai,
        )

    if args.rescan_queue:
        scanner.rescan_from_file(
            args.rescan_queue,
            use_ai=args.use_ai,
            limit=args.limit,
        )
    
    if args.stats or (not args.index and not args.scan and not args.rescan_queue):
        scanner.print_stats()


if __name__ == "__main__":
    main()
