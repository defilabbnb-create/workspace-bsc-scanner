"""
统一配置管理 - 使用 Pydantic
"""
from pydantic import BaseSettings, Field, validator
from typing import List, Optional
from pathlib import Path
from enum import Enum


class NetworkType(str, Enum):
    """网络类型"""
    BSC_MAINNET = "bsc_mainnet"
    BSC_TESTNET = "bsc_testnet"


class LogLevel(str, Enum):
    """日志级别"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class RPCSettings(BaseSettings):
    """RPC 配置"""
    endpoints: List[str] = Field(
        default=[
            "https://bsc.publicnode.com",
            "https://1rpc.io/bnb",
            "https://bsc-dataseed.binance.org"
        ],
        description="BSC RPC 节点列表"
    )
    timeout: int = Field(default=10, ge=1, le=60, description="超时时间（秒）")
    max_retries: int = Field(default=3, ge=0, le=10, description="最大重试次数")
    
    class Config:
        env_prefix = "BSC_RPC_"


class WebSocketSettings(BaseSettings):
    """WebSocket 配置"""
    endpoints: List[str] = Field(
        default=[
            "wss://bsc.publicnode.com",
            "wss://1rpc.io/bnb"
        ],
        description="WebSocket 端点列表"
    )
    ping_interval: int = Field(default=20, ge=5, le=60, description="Ping 间隔（秒）")
    ping_timeout: int = Field(default=10, ge=5, le=30, description="Ping 超时（秒）")
    reconnect_delay: int = Field(default=5, ge=1, le=60, description="重连延迟（秒）")
    
    class Config:
        env_prefix = "BSC_WSS_"


class LLMSettings(BaseSettings):
    """LLM 配置"""
    base_url: str = Field(default="http://127.0.0.1:1234/v1", description="LLM API 地址")
    
    # 模型配置
    model_122b: str = Field(default="qwen3.5-122b-a10b-mlx-finetuned", description="122B 模型")
    model_32b: str = Field(default="qwen2.5-coder:32b-instruct", description="32B 模型")
    model_9b: str = Field(default="qwen3.5-9b-mlx", description="9B 模型")
    
    # 推理参数
    max_tokens: int = Field(default=32768, ge=512, le=65536, description="最大 tokens")
    temperature: float = Field(default=0.1, ge=0.0, le=2.0, description="温度")
    top_p: float = Field(default=0.9, ge=0.0, le=1.0, description="Top-p")
    
    # 超时配置
    timeout: int = Field(default=120, ge=10, le=600, description="推理超时（秒）")
    
    class Config:
        env_prefix = "LLM_"


class DatabaseSettings(BaseSettings):
    """数据库配置"""
    path: Path = Field(default=Path("data/scanner.db"), description="数据库路径")
    
    # 连接池配置
    pool_size: int = Field(default=5, ge=1, le=20, description="连接池大小")
    max_overflow: int = Field(default=10, ge=0, le=50, description="最大溢出连接数")
    
    # 性能配置
    wal_mode: bool = Field(default=True, description="启用 WAL 模式")
    busy_timeout: int = Field(default=5000, ge=1000, le=30000, description="忙碌超时（毫秒）")
    cache_size: int = Field(default=10000, ge=1000, le=100000, description="缓存大小（页）")
    
    class Config:
        env_prefix = "DB_"


class CacheSettings(BaseSettings):
    """缓存配置"""
    # Redis 配置
    redis_enabled: bool = Field(default=False, description="启用 Redis")
    redis_host: str = Field(default="localhost", description="Redis 主机")
    redis_port: int = Field(default=6379, ge=1, le=65535, description="Redis 端口")
    redis_db: int = Field(default=0, ge=0, le=15, description="Redis 数据库")
    redis_password: Optional[str] = Field(default=None, description="Redis 密码")
    
    # 缓存策略
    ttl_contract_info: int = Field(default=86400, ge=60, description="合约信息 TTL（秒）")
    ttl_scan_result: int = Field(default=3600, ge=60, description="扫描结果 TTL（秒）")
    
    # 内存缓存
    memory_cache_size: int = Field(default=1000, ge=100, le=10000, description="内存缓存大小")
    
    class Config:
        env_prefix = "CACHE_"


class ScanSettings(BaseSettings):
    """扫描配置"""
    # 超时配置
    static_timeout: int = Field(default=10, ge=1, le=60, description="静态分析超时（秒）")
    ai_timeout: int = Field(default=120, ge=10, le=600, description="AI 审计超时（秒）")
    dynamic_timeout: int = Field(default=300, ge=60, le=1800, description="动态分析超时（秒）")
    
    # 并发配置
    max_concurrent: int = Field(default=5, ge=1, le=20, description="最大并发数")
    
    # 功能开关
    enable_ai: bool = Field(default=True, description="启用 AI 审计")
    enable_slither: bool = Field(default=True, description="启用 Slither")
    enable_mythril: bool = Field(default=False, description="启用 Mythril")
    
    # 风险阈值
    alert_threshold: int = Field(default=80, ge=0, le=100, description="告警阈值")
    
    class Config:
        env_prefix = "SCAN_"


class MonitorSettings(BaseSettings):
    """监控配置"""
    # 过滤配置
    min_balance_bnb: float = Field(default=0.0, ge=0.0, description="最小余额（BNB）")
    min_fund_value_usd: float = Field(default=1000.0, ge=0.0, description="最小资金池价值（USD）")
    
    # 监控间隔
    heartbeat_interval: int = Field(default=30, ge=10, le=300, description="心跳间隔（秒）")
    
    # 功能开关
    enable_pending_tx: bool = Field(default=False, description="启用 Pending TX 监控")
    enable_telegram_push: bool = Field(default=False, description="启用 Telegram 推送")
    
    class Config:
        env_prefix = "MONITOR_"


class TelegramSettings(BaseSettings):
    """Telegram 配置"""
    bot_token: Optional[str] = Field(default=None, description="Bot Token")
    chat_id: Optional[str] = Field(default=None, description="Chat ID")
    target: str = Field(default="David", description="推送目标")
    
    # 推送配置
    enable_push: bool = Field(default=False, description="启用推送")
    push_threshold: int = Field(default=80, ge=0, le=100, description="推送阈值")
    
    class Config:
        env_prefix = "TG_"


class LoggingSettings(BaseSettings):
    """日志配置"""
    level: LogLevel = Field(default=LogLevel.INFO, description="日志级别")
    
    # 文件配置
    log_dir: Path = Field(default=Path("logs"), description="日志目录")
    log_file: str = Field(default="scanner.log", description="日志文件名")
    
    # 轮转配置
    max_bytes: int = Field(default=10485760, ge=1048576, description="最大文件大小（字节）")
    backup_count: int = Field(default=5, ge=1, le=20, description="备份文件数量")
    
    # 格式配置
    json_format: bool = Field(default=False, description="使用 JSON 格式")
    
    class Config:
        env_prefix = "LOG_"


class Settings(BaseSettings):
    """全局配置"""
    # 基础配置
    network: NetworkType = Field(default=NetworkType.BSC_MAINNET, description="网络类型")
    project_root: Path = Field(default=Path(__file__).parent.parent, description="项目根目录")
    
    # 子配置
    rpc: RPCSettings = RPCSettings()
    wss: WebSocketSettings = WebSocketSettings()
    llm: LLMSettings = LLMSettings()
    database: DatabaseSettings = DatabaseSettings()
    cache: CacheSettings = CacheSettings()
    scan: ScanSettings = ScanSettings()
    monitor: MonitorSettings = MonitorSettings()
    telegram: TelegramSettings = TelegramSettings()
    logging: LoggingSettings = LoggingSettings()
    
    # API Keys
    bscscan_api_key: Optional[str] = Field(default=None, description="BscScan API Key")
    xiaoyu_api_key: Optional[str] = Field(default=None, description="小鱼 API Key")
    
    @validator('project_root', pre=True, always=True)
    def resolve_project_root(cls, v):
        """解析项目根目录"""
        return Path(v).resolve()
    
    @validator('database', pre=True, always=True)
    def resolve_database_path(cls, v, values):
        """解析数据库路径"""
        if isinstance(v, dict) and 'path' in v:
            v['path'] = values['project_root'] / v['path']
        return v
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# 全局配置实例
settings = Settings()


# 便捷函数
def get_settings() -> Settings:
    """获取全局配置"""
    return settings


def reload_settings():
    """重新加载配置"""
    global settings
    settings = Settings()
    return settings


# 使用示例
if __name__ == "__main__":
    # 获取配置
    config = get_settings()
    
    print(f"网络: {config.network}")
    print(f"RPC 端点: {config.rpc.endpoints[0]}")
    print(f"LLM 模型: {config.llm.model_122b}")
    print(f"数据库路径: {config.database.path}")
    print(f"日志级别: {config.logging.level}")
    
    # 验证配置
    print(f"\n配置验证:")
    print(f"  RPC 超时: {config.rpc.timeout}s")
    print(f"  最大并发: {config.scan.max_concurrent}")
    print(f"  告警阈值: {config.scan.alert_threshold}")
    
    # 导出配置
    print(f"\n配置 JSON:")
    print(config.json(indent=2))
