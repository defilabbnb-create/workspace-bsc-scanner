#!/usr/bin/env python3
"""小时批次合约分析器 - 按类别深度扫描"""

import sys
import logging
from pathlib import Path
from datetime import datetime, timedelta

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.db import Database
from src.scanner import Scanner
from src.dapp_classifier import DAppClassifier

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S"
)
log = logging.getLogger(__name__)


class HourlyContractAnalyzer:
    """小时批次合约分析器"""
    
    def __init__(self):
        self.db = Database()
        self.scanner = Scanner()
        self.classifier = DAppClassifier()
    
    def get_pending_contracts(self, hours_back: int = 1) -> list[dict]:
        """获取最近 N 小时内待分析的合约"""
        cutoff = (datetime.now() - timedelta(hours=hours_back)).isoformat()
        with self.db._conn() as conn:
            rows = conn.execute(
                """SELECT address, balance_wei, is_opensource, source_type, metadata_json, observed_at
                   FROM observed_contracts
                   WHERE scan_status = 'collected'
                     AND observed_at >= ?
                     AND COALESCE(json_extract(metadata_json, '$.lifecycle_state'), 'pending-source') = 'source-ready'
                   ORDER BY observed_at DESC""",
                (cutoff,)
            ).fetchall()
            return [dict(r) for r in rows]
    
    def analyze_batch(self, limit: int = 100):
        """批量分析合约"""
        contracts = self.get_pending_contracts(hours_back=1)
        
        if not contracts:
            log.info("✅ 无待分析合约")
            return
        
        log.info(f"📋 待分析合约: {len(contracts)} 个")
        
        # 按类别分组
        by_category = {'token': [], 'dapp': [], 'other': []}
        
        for contract in contracts[:limit]:
            address = contract['address']
            
            # 读取字节码
            bytecode_path = ROOT / "data" / "bytecode" / f"{address}.bin"
            if not bytecode_path.exists():
                log.warning(f"  ⚠️  {address[:10]}... 字节码文件不存在")
                continue
            
            bytecode = bytecode_path.read_text()
            
            # 分类
            result = self.classifier.analyze_contract(address, bytecode)
            broad_category = result.get('broad_category', 'other')
            subtype = result.get('subtype', 'unknown')
            
            by_category[broad_category].append({
                'address': address,
                'subtype': subtype,
                'is_opensource': contract['is_opensource'],
            })
            
            log.info(f"  📍 {address[:10]}... -> {broad_category}/{subtype}")
        
        # 按类别深度扫描
        log.info(f"\n📊 分类统计:")
        log.info(f"  🪙 Token: {len(by_category['token'])}")
        log.info(f"  🎯 DApp: {len(by_category['dapp'])}")
        log.info(f"  📦 Other: {len(by_category['other'])}")
        
        scanned_count = 0
        
        # Token 类：轻扫
        for item in by_category['token']:
            try:
                self.scanner.scan(item['address'], use_ai=False, save=True, enable_poa=False)
                self._mark_scanned(item['address'], 'token', item.get('subtype', 'token'))
                scanned_count += 1
            except Exception as e:
                log.error(f"  ❌ Token 扫描失败 {item['address'][:10]}...: {e}")
        
        # DApp 类：深扫
        for item in by_category['dapp']:
            try:
                self.scanner.scan(item['address'], use_ai=True, save=True, enable_poa=False)
                self._mark_scanned(item['address'], 'dapp', item.get('subtype', 'custom_dapp'))
                scanned_count += 1
            except Exception as e:
                log.error(f"  ❌ DApp 扫描失败 {item['address'][:10]}...: {e}")
        
        # Other 类：中度扫描
        for item in by_category['other']:
            try:
                self.scanner.scan(item['address'], use_ai=False, save=True, enable_poa=False)
                self._mark_scanned(item['address'], 'other', item.get('subtype', 'unknown'))
                scanned_count += 1
            except Exception as e:
                log.error(f"  ❌ Other 扫描失败 {item['address'][:10]}...: {e}")
        
        log.info(f"\n✅ 批次分析完成: {scanned_count}/{len(contracts)} 成功")
    
    def _mark_scanned(self, address: str, broad_category: str, subtype: str):
        """标记为已扫描"""
        with self.db._conn() as conn:
            conn.execute(
                """UPDATE observed_contracts
                   SET scan_status = 'scanned',
                       metadata_json = json_set(
                           COALESCE(metadata_json, '{}'),
                           '$.broad_category', ?,
                           '$.subtype', ?
                       )
                   WHERE address = ?""",
                (broad_category, subtype, address)
            )


if __name__ == "__main__":
    analyzer = HourlyContractAnalyzer()
    analyzer.analyze_batch(limit=100)
