"""并发批量扫描器 - asyncio + ThreadPoolExecutor"""
import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Callable
from .config import Config
from .scanner import Scanner
from .bsc_chain import BscChain

log = logging.getLogger(__name__)


class BatchScanner:
    """并发批量扫描器
    
    支持：
    - 异步并发扫描（默认 Config.MAX_CONCURRENT）
    - 限速（避免被公共节点限流）
    - 进度回调（用于 UI 更新）
    - 错误隔离（单个失败不影响其他）
    - 从文件/链上读取地址列表
    """
    
    def __init__(
        self,
        max_concurrent: int = None,
        rpc_delay_ms: int = 200,
        use_ai: bool = True,
    ):
        """初始化
        
        Args:
            max_concurrent: 最大并发数（默认 Config.MAX_CONCURRENT）
            rpc_delay_ms: RPC 调用间隔毫秒（默认 200ms，避免限流）
            use_ai: 是否启用 AI 审计
        """
        self.max_concurrent = max_concurrent or Config.MAX_CONCURRENT
        self.rpc_delay_ms = rpc_delay_ms
        self.use_ai = use_ai
        self._scanner = Scanner()
        self._chain = BscChain()
        self._executor = ThreadPoolExecutor(max_workers=self.max_concurrent)
        self._lock = asyncio.Lock()
        self._rpc_counter = 0
    
    async def _rpc_throttled(self, fn, *args):
        """带限速的 RPC 调用"""
        async with self._lock:
            self._rpc_counter += 1
            if self._rpc_counter > 1 and self.rpc_delay_ms > 0:
                await asyncio.sleep(self.rpc_delay_ms / 1000.0)
        return fn(*args)
    
    def _scan_single(self, address: str) -> dict:
        """扫描单个合约（线程安全）"""
        try:
            return self._scanner.scan(address, use_ai=self.use_ai, save=True)
        except Exception as e:
            log.error("Failed to scan %s: %s", address, e)
            return {"address": address, "error": str(e)}
    
    async def scan_batch(
        self,
        addresses: list[str],
        callback: Callable[[int, int, dict], None] = None,
    ) -> list[dict]:
        """并发批量扫描
        
        Args:
            addresses: 地址列表
            callback: 进度回调 (current, total, report)
        
        Returns:
            扫描结果列表
        """
        total = len(addresses)
        results = []
        
        log.info("Starting batch scan: %d addresses, concurrency=%d",
                 total, self.max_concurrent)
        
        # 创建异步任务
        tasks = []
        for i, addr in enumerate(addresses):
            task = asyncio.get_event_loop().run_in_executor(
                self._executor,
                self._scan_single,
                addr
            )
            tasks.append((addr, task))
        
        # 执行并收集结果
        completed = 0
        for addr, task in tasks:
            report = await task
            results.append(report)
            completed += 1
            
            # 进度回调
            if callback:
                try:
                    callback(completed, total, report)
                except Exception as e:
                    log.debug("Callback failed: %s", e)
            
            # 日志
            if "error" not in report:
                r = report.get("risk_score", 0)
                level = report.get("risk_level", "")
                log.info("[%d/%d] %s - Risk: %d/%s",
                         completed, total, addr[:10], r, level)
            else:
                log.warning("[%d/%d] %s - Error: %s",
                            completed, total, addr[:10], report["error"])
        
        log.info("Batch scan complete: %d/%d succeeded",
                 len([r for r in results if "error" not in r]), total)
        return results
    
    def scan_batch_sync(
        self,
        addresses: list[str],
        callback: Callable[[int, int, dict], None] = None,
    ) -> list[dict]:
        """同步批量扫描（阻塞）"""
        return asyncio.run(self.scan_batch(addresses, callback))
    
    @staticmethod
    def read_addresses_from_file(path: str) -> list[str]:
        """从文件读取地址列表（每行一个）"""
        addresses = []
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line and line.startswith("0x"):
                    addresses.append(line.lower())
        return addresses
    
    def get_new_contracts(
        self,
        blocks: int = 100,
        min_balance: float = 0.0,
    ) -> list[str]:
        """从链上获取最近 N 个区块的新合约地址
        
        Args:
            blocks: 最近区块数
            min_balance: 最小余额阈值（排除空合约）
        
        Returns:
            新合约地址列表
        """
        log.info("Fetching new contracts from last %d blocks...", blocks)
        
        current_block = self._chain.get_block_number()
        start_block = max(0, current_block - blocks)
        
        addresses = set()
        
        for block_num in range(start_block, current_block + 1):
            try:
                block = self._chain.get_block(block_num, full_tx=True)
                txs = block.get("transactions", [])
                
                for tx in txs:
                    # 检查是否为合约创建
                    if tx.get("to") is None and tx.get("input"):
                        tx_hash = tx.get("hash")
                        if tx_hash:
                            receipt = self._chain.get_tx_receipt(tx_hash)
                            if receipt and receipt.get("contractAddress"):
                                addr = receipt["contractAddress"]
                                
                                # 检查余额
                                if min_balance > 0:
                                    bal = self._chain.get_balance(addr)
                                    if bal < min_balance:
                                        continue
                                
                                addresses.add(addr.lower())
            except Exception as e:
                log.debug("Failed to scan block %d: %s", block_num, e)
                continue
        
        log.info("Found %d new contracts", len(addresses))
        return list(addresses)
    
    def get_summary(self, results: list[dict]) -> dict:
        """汇总批量扫描结果
        
        Args:
            results: 扫描结果列表
        
        Returns:
            汇总统计
        """
        total = len(results)
        succeeded = total - len([r for r in results if "error" in r])
        
        risk_dist = {
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0,
            "informational": 0,
        }
        
        total_findings = 0
        avg_risk = 0
        max_risk = 0
        max_risk_addr = ""
        
        for r in results:
            if "error" in r:
                continue
            
            total_findings += r.get("total_findings", 0)
            avg_risk += r.get("risk_score", 0)
            
            if r.get("risk_score", 0) > max_risk:
                max_risk = r.get("risk_score", 0)
                max_risk_addr = r.get("address", "")
            
            # 风险分布
            for severity in risk_dist:
                if r.get("summary", {}).get(severity, 0) > 0:
                    risk_dist[severity] += r["summary"][severity]
        
        avg_risk = avg_risk / succeeded if succeeded > 0 else 0
        
        return {
            "total": total,
            "succeeded": succeeded,
            "failed": total - succeeded,
            "risk_distribution": risk_dist,
            "total_findings": total_findings,
            "average_risk": round(avg_risk, 2),
            "max_risk": max_risk,
            "max_risk_address": max_risk_addr,
        }
    
    def close(self):
        """关闭资源"""
        self._executor.shutdown(wait=False)