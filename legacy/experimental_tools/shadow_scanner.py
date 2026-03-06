"""影子扫描模式 - 实时监控 BSC Pending Transactions"""
import logging
import asyncio
from datetime import datetime, timezone
from web3 import Web3
from .bsc_chain import BscChain
from .static_analyzer import StaticAnalyzer
from .db import Database

log = logging.getLogger(__name__)


class ShadowScanner:
    """影子扫描器 - 实时监控新部署合约"""
    
    def __init__(self):
        self.chain = BscChain()
        self.analyzer = StaticAnalyzer()
        self.db = Database()
        self.alerts = []
        self.running = False
        
    async def start(self):
        """启动影子扫描"""
        self.running = True
        log.info("🕵️ 影子扫描模式启动")
        
        # 订阅新区块
        while self.running:
            try:
                latest_block = self.chain.w3.eth.block_number
                block = self.chain.w3.eth.get_block(latest_block, full_transactions=True)
                
                for tx in block.transactions:
                    # 检测合约部署交易
                    if tx.to is None:  # 合约创建交易
                        await self._scan_deployment(tx)
                
                await asyncio.sleep(3)  # 每3秒检查一次新区块
                
            except Exception as e:
                log.error(f"影子扫描错误: {e}")
                await asyncio.sleep(5)
    
    async def _scan_deployment(self, tx):
        """扫描新部署的合约"""
        try:
            # 获取交易回执
            receipt = self.chain.w3.eth.get_transaction_receipt(tx.hash)
            if not receipt or not receipt.contractAddress:
                return
            
            contract_address = receipt.contractAddress
            log.info(f"🔍 发现新合约部署: {contract_address}")
            
            # 获取字节码
            bytecode = self.chain.w3.eth.get_code(contract_address).hex()
            if len(bytecode) < 10:
                return
            
            # 尝试反编译（简化版：直接分析字节码模式）
            findings = self._analyze_bytecode(bytecode, contract_address)
            
            # 检测高危漏洞
            critical_findings = [f for f in findings if f['severity'] in ('critical', 'high')]
            
            if critical_findings:
                alert = {
                    'address': contract_address,
                    'tx_hash': tx.hash.hex(),
                    'block': receipt.blockNumber,
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'findings': critical_findings,
                    'risk_score': len(critical_findings) * 15,
                    'deployer': tx['from'],
                }
                
                self.alerts.append(alert)
                log.warning(f"🚨 高危合约检测: {contract_address} - {len(critical_findings)} 个漏洞")
                
                # 保存到数据库
                self._save_alert(alert)
                
        except Exception as e:
            log.error(f"扫描部署交易失败: {e}")
    
    def _analyze_bytecode(self, bytecode: str, address: str) -> list[dict]:
        """分析字节码模式"""
        findings = []
        
        # 字节码特征检测
        patterns = {
            'delegatecall': {
                'signature': 'f4',  # DELEGATECALL opcode
                'severity': 'critical',
                'desc': '检测到 delegatecall 调用'
            },
            'selfdestruct': {
                'signature': 'ff',  # SELFDESTRUCT opcode
                'severity': 'high',
                'desc': '合约可被销毁'
            },
            'call_value': {
                'signature': 'f1',  # CALL opcode
                'severity': 'high',
                'desc': '检测到外部调用'
            },
        }
        
        for rule_id, pattern in patterns.items():
            if pattern['signature'] in bytecode.lower():
                findings.append({
                    'rule_id': rule_id,
                    'severity': pattern['severity'],
                    'description': pattern['desc'],
                    'address': address,
                    'bytecode_offset': bytecode.find(pattern['signature']),
                })
        
        return findings
    
    def _save_alert(self, alert: dict):
        """保存告警到数据库"""
        try:
            with self.db._conn() as conn:
                conn.execute("""
                    INSERT INTO shadow_alerts 
                    (address, tx_hash, block_number, deployer, risk_score, findings_json, alert_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    alert['address'],
                    alert['tx_hash'],
                    alert['block'],
                    alert['deployer'],
                    alert['risk_score'],
                    str(alert['findings']),
                    alert['timestamp'],
                ))
        except Exception as e:
            log.error(f"保存告警失败: {e}")
    
    def get_recent_alerts(self, limit: int = 20) -> list[dict]:
        """获取最近的告警"""
        return self.alerts[-limit:]
    
    def stop(self):
        """停止影子扫描"""
        self.running = False
        log.info("🛑 影子扫描模式停止")


# 创建数据库表
def init_shadow_db():
    """初始化影子扫描数据库表"""
    db = Database()
    with db._conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS shadow_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                address TEXT NOT NULL,
                tx_hash TEXT,
                block_number INTEGER,
                deployer TEXT,
                risk_score INTEGER,
                findings_json TEXT,
                alert_time TEXT NOT NULL,
                status TEXT DEFAULT 'new'
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_shadow_alerts_time 
            ON shadow_alerts(alert_time DESC)
        """)
