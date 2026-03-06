"""BSC 链交互 - 纯公共 RPC，无需 API Key"""
import logging
import itertools
import json
import requests
from web3 import Web3
from web3.middleware import ExtraDataToPOAMiddleware
from .config import Config

log = logging.getLogger(__name__)


class BscChain:
    def __init__(self):
        self._rpc_cycle = itertools.cycle(Config.BSC_RPCS)
        self._w3_cache = {}
        self.w3 = self._get_w3()
    
    def _get_w3(self) -> Web3:
        """获取下一个可用的 Web3 连接"""
        for _ in range(len(Config.BSC_RPCS)):
            rpc = next(self._rpc_cycle)
            if rpc in self._w3_cache:
                return self._w3_cache[rpc]
            w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 10}))
            
            # ✅ 注入 PoA 中间件（BSC 必需，Web3.py 7.x 版本）
            w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
            
            try:
                if w3.is_connected():
                    self._w3_cache[rpc] = w3
                    log.debug("Connected to %s", rpc)
                    return w3
            except Exception:
                log.debug("RPC %s unreachable, trying next", rpc)
        return Web3(Web3.HTTPProvider(Config.BSC_RPCS[0]))
    
    def _call(self, fn, *args, retries=2):
        """带故障转移的 Web3 调用"""
        for attempt in range(retries + 1):
            try:
                return fn(self.w3, *args)
            except Exception as e:
                if attempt < retries:
                    log.debug("RPC failed (%s), switching...", e)
                    self.w3 = self._get_w3()
                else:
                    raise
    
    def get_balance(self, address: str) -> float:
        """获取 BNB 余额"""
        try:
            addr = Web3.to_checksum_address(address)
            bal = self._call(lambda w3, a: w3.eth.get_balance(a), addr)
            return bal / 1e18
        except Exception as e:
            log.warning("get_balance failed: %s", e)
            return 0.0
    
    def is_contract(self, address: str) -> bool:
        """检查是否为合约"""
        try:
            addr = Web3.to_checksum_address(address)
            code = self._call(lambda w3, a: w3.eth.get_code(a), addr)
            return len(code) > 0
        except Exception as e:
            log.warning("is_contract failed: %s", e)
            return False
    
    def get_bytecode(self, address: str) -> str | None:
        """获取合约字节码"""
        try:
            addr = Web3.to_checksum_address(address)
            code = self._call(lambda w3, a: w3.eth.get_code(a), addr)
            if len(code) > 0:
                return code.hex()
            return None
        except Exception as e:
            log.warning("get_bytecode failed: %s", e)
            return None
    
    def get_block_number(self) -> int:
        """获取最新区块号"""
        return self._call(lambda w3: w3.eth.block_number)
    
    def get_block(self, block_number: int | str = "latest", full_tx: bool = False) -> dict:
        """获取区块信息"""
        return self._call(lambda w3, b, f: w3.eth.get_block(b, full_transactions=f),
                          block_number, full_tx)
    
    def get_tx_receipt(self, tx_hash: str) -> dict | None:
        """获取交易回执"""
        try:
            return self._call(lambda w3, h: w3.eth.get_transaction_receipt(h), tx_hash)
        except Exception:
            return None
    
    def get_source_code(self, address: str) -> dict | None:
        """优先尝试 XIAOYU，中转不可用时回退 BscScan"""
        providers = []
        if Config.XIAOYU_API_KEY:
            providers.append((Config.XIAOYU_BASE, Config.XIAOYU_API_KEY, "XIAOYU"))
        if Config.BSCSCAN_API_KEY:
            providers.append((Config.BSCSCAN_BASE, Config.BSCSCAN_API_KEY, "BSCSCAN"))

        for base_url, api_key, provider in providers:
            try:
                params = {
                    "module": "contract",
                    "action": "getsourcecode",
                    "address": address,
                    "apikey": api_key,
                }
                r = requests.get(base_url, params=params, timeout=15)
                data = r.json()
                if data.get("status") == "1" and data.get("result"):
                    item = data["result"][0]
                    raw_source = item.get("SourceCode", "")
                    if raw_source:
                        return {
                            "address": address,
                            "name": item.get("ContractName", ""),
                            "source": self._parse_source(raw_source),
                            "abi": item.get("ABI", ""),
                            "compiler": item.get("CompilerVersion", ""),
                            "proxy": item.get("Proxy", "0"),
                            "implementation": item.get("Implementation", ""),
                            "source_provider": provider,
                        }
            except Exception as e:
                log.debug("%s source fetch failed: %s", provider, e)
        return None
    
    @staticmethod
    def _parse_source(raw: str) -> str:
        """解析 BscScan 源码格式"""
        raw = raw.strip()
        if raw.startswith("{{"):
            try:
                data = json.loads(raw[1:-1])
                sources = data.get("sources", {})
                parts = []
                for path, info in sources.items():
                    parts.append("// File: {}\n{}".format(path, info.get("content", "")))
                return "\n\n".join(parts) if parts else raw
            except (json.JSONDecodeError, AttributeError):
                return raw
        return raw
    
    def get_contract_info(self, address: str) -> dict:
        """获取合约综合信息"""
        info = {"address": address}
        
        # 尝试获取源码
        source_data = self.get_source_code(address)
        if source_data:
            info.update(source_data)
        
        # 余额
        info["balance_bnb"] = self.get_balance(address)
        
        # 字节码（无源码时）
        if "source" not in info:
            bytecode = self.get_bytecode(address)
            if bytecode:
                info["bytecode"] = bytecode
                info["has_bytecode"] = True
                info["bytecode_size"] = len(bytecode) // 2
        
        return info
