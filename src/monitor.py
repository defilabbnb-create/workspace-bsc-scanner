"""BSC 新合约部署监听模块"""
import asyncio
import logging
import itertools
import json
import signal
from concurrent.futures import ThreadPoolExecutor
from web3 import Web3
from websockets import connect

from .config import Config
from .bsc_chain import BscChain
from .scanner import Scanner

log = logging.getLogger(__name__)


class ContractMonitor:
    def __init__(self, min_balance_bnb: float = 0.0):
        self.min_balance_bnb = min_balance_bnb
        self.chain = BscChain()
        self.scanner = Scanner()
        self._ws_cycle = itertools.cycle(Config.BSC_WSS)
        self._running = False
        self._executor = ThreadPoolExecutor(max_workers=3)
        self._stats = {"blocks": 0, "contracts": 0, "scanned": 0, "errors": 0}
    
    def _next_ws(self) -> str:
        """获取下一个 WSS 节点"""
        return next(self._ws_cycle)
    
    async def _subscribe_new_heads(self, ws_url: str):
        """订阅 newHeads，yield 新区块号"""
        sub_msg = json.dumps({
            "jsonrpc": "2.0", "id": 1,
            "method": "eth_subscribe", "params": ["newHeads"]
        })
        
        async with connect(ws_url, close_timeout=5, ping_interval=20, ping_timeout=10) as ws:
            await ws.send(sub_msg)
            resp = json.loads(await ws.recv())
            if "error" in resp:
                raise Exception("Subscription failed: {}".format(resp["error"]))
            
            log.info("Subscribed to newHeads on %s", ws_url)
            
            async for message in ws:
                data = json.loads(message)
                if "params" in data and "result" in data["params"]:
                    block_hex = data["params"]["result"].get("number")
                    if block_hex:
                        yield int(block_hex, 16)
    
    def _scan_contract(self, address: str, block_number: int):
        """同步扫描（在线程池中运行）"""
        try:
            report = self.scanner.scan(address, use_ai=True, save=True)
            s = report.get("summary", {})
            log.info("  [Block #%d] %s → risk=%d/%s 🔴%d 🟠%d 🟡%d",
                     block_number, address[:16] + "...",
                     report.get("risk_score", 0), report.get("risk_level", "?"),
                     s.get("critical", 0), s.get("high", 0), s.get("medium", 0))
            self._stats["scanned"] += 1
            
            if s.get("critical", 0) > 0:
                log.warning("  ⚠️ CRITICAL: %s", address)
        except Exception as e:
            log.error("  Scan failed %s: %s", address[:16], e)
            self._stats["errors"] += 1
    
    async def _process_block(self, block_number: int):
        """处理新区块，找出新合约部署"""
        try:
            block = self.chain.get_block(block_number, full_tx=True)
            txs = block.get("transactions", [])
            self._stats["blocks"] += 1
            
            new_contracts = []
            for tx in txs:
                try:
                    if tx.get("to") is not None:
                        continue
                    
                    tx_hash = tx.get("hash")
                    if not tx_hash:
                        continue
                    
                    receipt = self.chain.get_tx_receipt(tx_hash)
                    if not receipt:
                        continue
                    
                    contract_addr = receipt.get("contractAddress")
                    if not contract_addr:
                        continue
                    
                    contract_addr = Web3.to_checksum_address(contract_addr)
                    
                    # 余额过滤
                    if self.min_balance_bnb > 0:
                        balance = self.chain.get_balance(contract_addr)
                        if balance < self.min_balance_bnb:
                            continue
                    
                    new_contracts.append(contract_addr)
                    self._stats["contracts"] += 1
                    
                except Exception as e:
                    log.debug("TX parse error: %s", e)
                    continue
            
            if new_contracts:
                log.info("Block #%d: %d new contracts, %d txs total",
                         block_number, len(new_contracts), len(txs))
                
                # 在线程池中并发扫描，不阻塞事件循环
                loop = asyncio.get_event_loop()
                for addr in new_contracts:
                    loop.run_in_executor(self._executor, self._scan_contract, addr, block_number)
            
        except Exception as e:
            log.error("Block #%d process error: %s", block_number, e)
    
    async def run(self):
        """启动监听，自动重连"""
        self._running = True
        log.info("Monitor started (min_balance=%.4f BNB)", self.min_balance_bnb)
        log.info("Latest block: #%d", self.chain.get_block_number())
        
        while self._running:
            ws_url = self._next_ws()
            try:
                log.info("Connecting to %s ...", ws_url)
                async for block_number in self._subscribe_new_heads(ws_url):
                    if not self._running:
                        break
                    await self._process_block(block_number)
                    
            except Exception as e:
                log.warning("WS disconnected (%s): %s, reconnecting...", ws_url, e)
                await asyncio.sleep(3)
        
        self._executor.shutdown(wait=False)
        log.info("Monitor stopped. Stats: %s", self._stats)
    
    def stop(self):
        self._running = False


async def monitor(min_balance_bnb: float = 0.0):
    mon = ContractMonitor(min_balance_bnb=min_balance_bnb)
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, mon.stop)
        except NotImplementedError:
            pass
    await mon.run()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="BSC 新合约部署监听")
    parser.add_argument("--min-balance", type=float, default=0.0,
                        help="最小 BNB 余额阈值")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S"
    )
    
    try:
        asyncio.run(monitor(min_balance_bnb=args.min_balance))
    except KeyboardInterrupt:
        log.info("Stopped by user")


if __name__ == "__main__":
    main()
