# CODE_EXAMPLES.md - 本地模型参考代码（好代码长这样）
# 派任务时如果涉及类似模式，让模型先读这个文件

## 示例1: 正确的模块结构（bsc_chain.py 风格）
```python
"""BSC 链交互 - 纯公共 RPC"""
import itertools
import logging
from web3 import Web3
from src.config import Config

log = logging.getLogger(__name__)

class BscChain:
    def __init__(self):
        self._rpcs = itertools.cycle(Config.BSC_RPCS)
        self._w3_cache: dict[str, Web3] = {}

    def _get_w3(self, rpc: str) -> Web3:
        if rpc not in self._w3_cache:
            self._w3_cache[rpc] = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 10}))
        return self._w3_cache[rpc]

    def _call(self, fn, max_retries: int = 3):
        """带故障转移的 RPC 调用"""
        for i in range(max_retries):
            rpc = next(self._rpcs)
            try:
                w3 = self._get_w3(rpc)
                return fn(w3)
            except Exception as e:
                log.warning(f"RPC {rpc} 失败 ({i+1}/{max_retries}): {e}")
        raise ConnectionError(f"所有 RPC 节点均不可用 (尝试 {max_retries} 次)")

    def get_balance(self, address: str) -> float:
        raw = self._call(lambda w3: w3.eth.get_balance(Web3.to_checksum_address(address)))
        return float(Web3.from_wei(raw, "ether"))
```

## 示例2: 正确的数据库操作（db.py 风格）
```python
import sqlite3
from pathlib import Path

class Database:
    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or str(Path(__file__).parent.parent / "data" / "scanner.db")
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.row_factory = sqlite3.Row
        return conn

    def save_scan(self, report: dict) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO scans (address, risk_score, ...) VALUES (?, ?, ...)",
                (report["address"], report["risk_score"], ...)
            )
```

## 示例3: 正确的 CLI 入口（argparse subparsers）
```python
#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

def cmd_scan(args):
    from src.scanner import Scanner
    s = Scanner()
    report = s.scan(args.address, use_ai=not args.no_ai)
    print(f"风险评分: {report['risk_score']}")

def cmd_stats(args):
    from src.db import Database
    db = Database()
    stats = db.get_stats()
    print(f"总扫描: {stats['total_scans']}")

def main():
    parser = argparse.ArgumentParser(description="BSC Scanner")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="扫描合约")
    p_scan.add_argument("address", help="合约地址")
    p_scan.add_argument("--no-ai", action="store_true")
    p_scan.set_defaults(func=cmd_scan)

    p_stats = sub.add_parser("stats", help="统计")
    p_stats.set_defaults(func=cmd_stats)

    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
```

## 示例4: 正确的 pytest 测试
```python
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

class TestBscChain:
    def test_connection(self):
        from src.bsc_chain import BscChain
        chain = BscChain()
        block = chain.get_block_number()
        assert isinstance(block, int)
        assert block > 0

    def test_balance(self):
        from src.bsc_chain import BscChain
        chain = BscChain()
        balance = chain.get_balance("0x10ED43C718714eb63d5aA57B78B54704E256024E")
        assert isinstance(balance, float)
        assert balance >= 0
```
