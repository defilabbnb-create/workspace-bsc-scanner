"""BscScan API + Web3 RPC 交互（多 RPC 轮询）"""
import requests
import logging
import itertools
from web3 import Web3
from .config import Config

log = logging.getLogger(__name__)

class BscScanAPI:
    def __init__(self, api_key=None):
        self.api_key = api_key or Config.BSCSCAN_API_KEY
        self.base = Config.BSCSCAN_BASE
        self.session = requests.Session()
        # RPC 轮询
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
            try:
                if w3.is_connected():
                    self._w3_cache[rpc] = w3
                    return w3
            except Exception:
                log.debug("RPC %s unreachable, trying next", rpc)
        # fallback
        return Web3(Web3.HTTPProvider(Config.BSC_RPCS[0]))
    
    def _w3_call(self, fn, *args, retries=2):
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
    
    def _get(self, **params):
        params["apikey"] = self.api_key
        try:
            r = self.session.get(self.base, params=params, timeout=15)
            r.raise_for_status()
            data = r.json()
            if data.get("status") == "1":
                return data["result"]
            log.warning("BscScan API error: %s", data.get("message", "unknown"))
            return None
        except Exception as e:
            log.error("BscScan request failed: %s", e)
            return None
    
    def get_source_code(self, address: str) -> dict | None:
        """获取已验证合约的源码"""
        result = self._get(module="contract", action="getsourcecode", address=address)
        if result and isinstance(result, list) and len(result) > 0:
            item = result[0]
            raw_source = item.get("SourceCode", "")
            if raw_source:
                # BscScan 多文件格式: {{...}} 包裹的 JSON
                source = self._parse_source(raw_source)
                return {
                    "address": address,
                    "name": item.get("ContractName", ""),
                    "source": source,
                    "abi": item.get("ABI", ""),
                    "compiler": item.get("CompilerVersion", ""),
                    "optimization": item.get("OptimizationUsed", ""),
                    "runs": item.get("Runs", ""),
                    "license": item.get("LicenseType", ""),
                    "proxy": item.get("Proxy", "0"),
                    "implementation": item.get("Implementation", ""),
                }
            log.info("Contract %s: source not verified", address)
        return None
    
    @staticmethod
    def _parse_source(raw: str) -> str:
        """解析 BscScan 源码格式（支持单文件和多文件 JSON）"""
        raw = raw.strip()
        # 多文件格式: 双花括号 {{...}}
        if raw.startswith("{{"):
            try:
                import json
                data = json.loads(raw[1:-1])  # 去掉外层花括号
                sources = data.get("sources", {})
                parts = []
                for path, info in sources.items():
                    parts.append(f"// File: {path}\n{info.get('content', '')}")
                return "\n\n".join(parts) if parts else raw
            except (json.JSONDecodeError, AttributeError):
                return raw
        # 单文件格式: 直接返回
        return raw
    
    def get_abi(self, address: str) -> str | None:
        """获取合约 ABI"""
        result = self._get(module="contract", action="getabi", address=address)
        return result if result and result != "Contract source code not verified" else None
    
    def get_balance(self, address: str) -> float:
        """获取合约 BNB 余额（Web3 轮询）"""
        try:
            addr = Web3.to_checksum_address(address)
            bal = self._w3_call(lambda w3, a: w3.eth.get_balance(a), addr)
            return bal / 1e18
        except Exception as e:
            log.warning("get_balance failed: %s", e)
            return 0.0
    
    def get_contract_creation(self, addresses: list[str]) -> list[dict]:
        """获取合约创建信息（需要 API Key）"""
        addr_str = ",".join(addresses[:5])
        result = self._get(module="contract", action="getcontractcreation", contractaddresses=addr_str)
        return result if result else []
    
    def is_contract(self, address: str) -> bool:
        """检查地址是否为合约（Web3 轮询）"""
        try:
            addr = Web3.to_checksum_address(address)
            code = self._w3_call(lambda w3, a: w3.eth.get_code(a), addr)
            return len(code) > 0
        except Exception as e:
            log.warning("is_contract failed: %s", e)
            return False
    
    def get_bytecode(self, address: str) -> str | None:
        """获取合约字节码（Web3 轮询）"""
        try:
            addr = Web3.to_checksum_address(address)
            code = self._w3_call(lambda w3, a: w3.eth.get_code(a), addr)
            if len(code) > 0:
                return code.hex()
            return None
        except Exception as e:
            log.warning("get_bytecode failed: %s", e)
            return None
