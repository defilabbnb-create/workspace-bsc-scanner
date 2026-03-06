#!/usr/bin/env python3
"""小时批次合约分析器 - 按类别深度扫描"""

import sys
import json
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
            result = []
            for row in rows:
                item = dict(row)
                try:
                    item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
                except Exception:
                    item["metadata"] = {}
                result.append(item)
            return result
    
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
            metadata = contract.get('metadata') or {}
            broad_category = metadata.get('broad_category')
            subtype = metadata.get('subtype')
            bytecode = None

            # 优先复用采集阶段分类，缺失时才依赖字节码重算
            if not broad_category or broad_category == 'unknown':
                bytecode_path = ROOT / "data" / "bytecode" / f"{address}.bin"
                if not bytecode_path.exists():
                    log.warning(f"  ⚠️  {address[:10]}... 缺少预分类且字节码文件不存在")
                    continue
                bytecode = bytecode_path.read_text()
                result = self.classifier.analyze_contract(address, bytecode)
                broad_category = result.get('broad_category', 'other')
                subtype = result.get('subtype', 'unknown')
            else:
                subtype = subtype or 'unknown'

            if broad_category not in by_category:
                broad_category = 'other'
            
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
                result = self.scanner.scan(item['address'], use_ai=False, save=True, enable_poa=False)
                self._mark_scanned(item['address'], result, 'token', item.get('subtype', 'token'))
                scanned_count += 1
            except Exception as e:
                log.error(f"  ❌ Token 扫描失败 {item['address'][:10]}...: {e}")
        
        # DApp 类：深扫
        for item in by_category['dapp']:
            try:
                result = self.scanner.scan(item['address'], use_ai=True, save=True, enable_poa=False)
                self._mark_scanned(item['address'], result, 'dapp', item.get('subtype', 'custom_dapp'))
                scanned_count += 1
            except Exception as e:
                log.error(f"  ❌ DApp 扫描失败 {item['address'][:10]}...: {e}")
        
        # Other 类：中度扫描
        for item in by_category['other']:
            try:
                result = self.scanner.scan(item['address'], use_ai=False, save=True, enable_poa=False)
                self._mark_scanned(item['address'], result, 'other', item.get('subtype', 'unknown'))
                scanned_count += 1
            except Exception as e:
                log.error(f"  ❌ Other 扫描失败 {item['address'][:10]}...: {e}")
        
        log.info(f"\n✅ 批次分析完成: {scanned_count}/{len(contracts)} 成功")
    
    def _mark_scanned(self, address: str, scan_result: dict, broad_category: str, subtype: str):
        """标记为已扫描，并补充分类元数据。"""
        self.db.update_observed_contract_scan_result(address, 'scanned', scan_result)
        with self.db._conn() as conn:
            row = conn.execute(
                "SELECT metadata_json FROM observed_contracts WHERE address = ?",
                (address,),
            ).fetchone()
            metadata = {}
            if row:
                try:
                    metadata = json.loads(row["metadata_json"] or "{}")
                except Exception:
                    metadata = {}
            metadata["broad_category"] = broad_category
            metadata["subtype"] = subtype
            conn.execute(
                "UPDATE observed_contracts SET metadata_json = ? WHERE address = ?",
                (json.dumps(metadata, ensure_ascii=False), address),
            )


if __name__ == "__main__":
    analyzer = HourlyContractAnalyzer()
    analyzer.analyze_batch(limit=100)
