"""配置管理"""
import os
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent

class Config:
    # BscScan (可选，有 Key 时用于获取已验证源码)
    BSCSCAN_API_KEY = os.getenv("BSCSCAN_API_KEY", "")
    BSCSCAN_BASE = "https://api.bscscan.com/api"
    
    # 小鱼 API 中转站
    XIAOYU_API_KEY = os.getenv("XIAOYU_API_KEY", "sk-JmkeP7vRjvJ1XlP7GRWb4zdKjGlZhLvWMNdoLtfaYijMX7uP")
    XIAOYU_BASE = "https://zz.xiaoyuapi.com/api"
    
    # BSC RPC (按稳定性排序)
    BSC_RPCS = [
        "https://bsc.publicnode.com",
        "https://1rpc.io/bnb",
        "https://bsc-dataseed.binance.org",
        "https://bsc-dataseed1.binance.org",
        "https://bsc-dataseed2.binance.org",
        "https://bsc-dataseed3.binance.org",
        "https://bsc-dataseed4.binance.org",
        "https://bsc-dataseed1.defibit.io",
        "https://bsc-dataseed2.defibit.io",
        "https://bsc-dataseed1.ninicoin.io",
    ]
    BSC_RPC = os.getenv("BSC_RPC", BSC_RPCS[0])
    
    # WebSocket (监听事件用，按稳定性排序)
    BSC_WSS = [
        "wss://bsc.publicnode.com",
        "wss://1rpc.io/bnb",
        "wss://bsc-ws-node.nariox.org:443",
    ]
    BSC_WS = os.getenv("BSC_WS", BSC_WSS[0])
    
    # LLM (本地 MLX - 使用 122B 模型)
    LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://127.0.0.1:1234/v1")
    LLM_MODEL = os.getenv("LLM_MODEL", "qwen3.5-122b-finetuned")
    LLM_MAX_TOKENS = 4096
    
    # 数据库
    DB_PATH = PROJECT_ROOT / "data" / "scanner.db"
    
    # 扫描
    STATIC_TIMEOUT = 10  # 秒
    DYNAMIC_TIMEOUT = 300
    MAX_CONCURRENT = 5
    
    # 严重级别
    SEVERITY = {
        "critical": 4,
        "high": 3,
        "medium": 2,
        "low": 1,
        "informational": 0
    }
    
    @classmethod
    def load(cls, path=None):
        """从 JSON 文件加载配置覆盖"""
        p = path or PROJECT_ROOT / "config.json"
        if Path(p).exists():
            with open(p) as f:
                data = json.load(f)
            for k, v in data.items():
                if hasattr(cls, k.upper()):
                    setattr(cls, k.upper(), v)
        return cls
