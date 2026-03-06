"""
风险预评分器 - 10ms 快速过滤
"""
import logging
import hashlib
from typing import Dict

log = logging.getLogger(__name__)


class RiskPreScorer:
    """风险预评分器 - 快速过滤低风险合约"""
    
    def __init__(self):
        # 部署者黑名单（已知恶意地址）
        self.deployer_blacklist = set([
            # 添加已知恶意部署者地址
        ])
        
        # 危险操作码权重
        self.opcode_weights = {
            'ff': 30,  # SELFDESTRUCT
            'f4': 25,  # DELEGATECALL
            'f5': 20,  # CREATE2
            '3d3d3d3d': 15,  # 代理合约模式
            'f1': 10,  # CALL with value
        }
    
    def quick_score(self, bytecode: str, metadata: Dict) -> Dict:
        """
        10ms 内完成初步评分
        
        Args:
            bytecode: 合约字节码
            metadata: {
                'deployer': 部署者地址,
                'value': 部署时转账金额,
                'gas_price': Gas 价格,
                'balance': 当前余额
            }
        
        Returns:
            {
                'risk_score': 0-100,
                'priority': 'low'|'medium'|'high',
                'reasons': [原因列表]
            }
        """
        score = 0
        reasons = []
        
        # 1. 字节码特征检测
        bytecode_lower = bytecode.lower()
        
        for opcode, weight in self.opcode_weights.items():
            if opcode in bytecode_lower:
                score += weight
                reasons.append(f"危险操作码: {opcode}")
        
        # 2. 部署者特征
        deployer = metadata.get('deployer', '').lower()
        
        if deployer in self.deployer_blacklist:
            score += 50
            reasons.append(f"黑名单部署者: {deployer[:10]}...")
        
        # 检查是否是新地址（nonce = 0）
        if metadata.get('deployer_nonce', 0) == 0:
            score += 10
            reasons.append("新部署者地址")
        
        # 3. 资金特征
        value = metadata.get('value', 0)
        balance = metadata.get('balance', 0)
        
        if value > 100:  # 大额部署（> 100 BNB）
            score += 20
            reasons.append(f"大额部署: {value} BNB")
        
        if balance > 1000:  # 高余额
            score += 15
            reasons.append(f"高余额: {balance} BNB")
        
        # 4. Gas 价格特征
        gas_price = metadata.get('gas_price', 0)
        avg_gas_price = metadata.get('avg_gas_price', 5e9)
        
        if gas_price > avg_gas_price * 2:  # 高于平均 2 倍
            score += 15
            reasons.append("高 Gas 价格（急迫部署）")
        
        # 5. 字节码大小特征
        bytecode_size = len(bytecode) // 2
        
        if bytecode_size < 100:  # 极小合约（可能是代理）
            score += 10
            reasons.append("极小字节码（代理合约？）")
        elif bytecode_size > 24000:  # 接近上限
            score += 5
            reasons.append("超大字节码")
        
        # 6. 代码复杂度
        unique_opcodes = len(set(bytecode_lower[i:i+2] for i in range(0, len(bytecode_lower), 2)))
        
        if unique_opcodes < 20:  # 低复杂度
            score += 5
            reasons.append("低代码复杂度")
        
        # 确定优先级
        if score >= 70:
            priority = 'high'
        elif score >= 40:
            priority = 'medium'
        else:
            priority = 'low'
        
        return {
            'risk_score': min(100, score),
            'priority': priority,
            'reasons': reasons,
            'should_deep_scan': score >= 40
        }
    
    def add_to_blacklist(self, address: str):
        """添加到黑名单"""
        self.deployer_blacklist.add(address.lower())
    
    def remove_from_blacklist(self, address: str):
        """从黑名单移除"""
        self.deployer_blacklist.discard(address.lower())
