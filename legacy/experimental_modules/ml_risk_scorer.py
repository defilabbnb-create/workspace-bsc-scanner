"""
机器学习风险评分器
"""
import logging
import numpy as np
from typing import Dict, List
import hashlib

log = logging.getLogger(__name__)


class MLRiskScorer:
    """机器学习风险评分器"""
    
    def __init__(self):
        self.feature_weights = self._load_weights()
        self.historical_patterns = {}
    
    def _load_weights(self) -> Dict:
        """加载特征权重（基于历史数据训练）"""
        return {
            # 代码特征权重
            'selfdestruct': 0.25,
            'delegatecall': 0.20,
            'tx_origin': 0.15,
            'block_timestamp': 0.10,
            'unchecked_call': 0.18,
            'reentrancy_pattern': 0.30,
            'access_control_missing': 0.25,
            
            # 行为特征权重
            'high_gas_usage': 0.12,
            'frequent_transfers': 0.15,
            'suspicious_balance_changes': 0.20,
            
            # 相似性特征权重
            'similar_to_known_scam': 0.40,
            'code_clone_detected': 0.30,
        }
    
    def score(self, contract_data: Dict) -> Dict:
        """综合评分"""
        
        # 1. 提取特征
        features = self._extract_features(contract_data)
        
        # 2. 计算基础分数
        base_score = self._calculate_base_score(features)
        
        # 3. 相似性加权
        similarity_score = self._calculate_similarity_score(contract_data)
        
        # 4. 行为分析加权
        behavior_score = self._calculate_behavior_score(contract_data)
        
        # 5. 综合评分
        final_score = (
            base_score * 0.5 +
            similarity_score * 0.3 +
            behavior_score * 0.2
        )
        
        # 6. 置信度评估
        confidence = self._calculate_confidence(features)
        
        return {
            'risk_score': min(100, int(final_score)),
            'confidence': confidence,
            'breakdown': {
                'base': base_score,
                'similarity': similarity_score,
                'behavior': behavior_score
            },
            'features': features
        }
    
    def _extract_features(self, contract_data: Dict) -> Dict:
        """提取特征"""
        features = {}
        
        bytecode = contract_data.get('bytecode', '')
        source = contract_data.get('source_code', '')
        findings = contract_data.get('findings', [])
        
        # 代码特征
        features['has_selfdestruct'] = 'ff' in bytecode.lower()
        features['has_delegatecall'] = 'f4' in bytecode.lower()
        features['has_create2'] = 'f5' in bytecode.lower()
        
        # 源码特征（如果有）
        if source:
            features['has_tx_origin'] = 'tx.origin' in source
            features['has_block_timestamp'] = 'block.timestamp' in source
            features['has_assembly'] = 'assembly' in source
        
        # 漏洞特征
        features['critical_count'] = sum(
            1 for f in findings if f.get('severity') == 'critical'
        )
        features['high_count'] = sum(
            1 for f in findings if f.get('severity') == 'high'
        )
        
        # 复杂度特征
        features['bytecode_size'] = len(bytecode) // 2
        features['function_count'] = self._estimate_function_count(bytecode)
        
        return features
    
    def _calculate_base_score(self, features: Dict) -> float:
        """计算基础分数"""
        score = 0.0
        
        # 危险操作码
        if features.get('has_selfdestruct'):
            score += self.feature_weights['selfdestruct'] * 100
        if features.get('has_delegatecall'):
            score += self.feature_weights['delegatecall'] * 100
        
        # 源码特征
        if features.get('has_tx_origin'):
            score += self.feature_weights['tx_origin'] * 100
        if features.get('has_block_timestamp'):
            score += self.feature_weights['block_timestamp'] * 100
        
        # 漏洞数量
        score += features.get('critical_count', 0) * 30
        score += features.get('high_count', 0) * 15
        
        return min(100, score)
    
    def _calculate_similarity_score(self, contract_data: Dict) -> float:
        """计算相似性分数"""
        bytecode = contract_data.get('bytecode', '')
        
        if not bytecode:
            return 0.0
        
        # 计算字节码哈希
        code_hash = hashlib.md5(bytecode.encode()).hexdigest()
        
        # 检查是否与已知恶意合约相似
        # （这里简化处理，实际应该查询数据库）
        if code_hash in self.historical_patterns:
            return self.historical_patterns[code_hash]
        
        # 简单的模式匹配
        suspicious_patterns = [
            'ff5b',  # SELFDESTRUCT + JUMPDEST
            'f4600',  # DELEGATECALL + PUSH
            '3d3d3d3d',  # 代理合约模式
        ]
        
        pattern_matches = sum(
            1 for pattern in suspicious_patterns
            if pattern in bytecode.lower()
        )
        
        return min(100, pattern_matches * 25)
    
    def _calculate_behavior_score(self, contract_data: Dict) -> float:
        """计算行为分数"""
        # 简化版本，实际应该分析链上交易历史
        balance = contract_data.get('balance_bnb', 0)
        
        score = 0.0
        
        # 高余额但无源码 = 可疑
        if balance > 10 and not contract_data.get('source_code'):
            score += 30
        
        # 字节码过小 = 可能是代理
        bytecode_size = len(contract_data.get('bytecode', '')) // 2
        if bytecode_size < 100:
            score += 20
        
        return min(100, score)
    
    def _calculate_confidence(self, features: Dict) -> float:
        """计算置信度"""
        # 特征越多，置信度越高
        feature_count = sum(1 for v in features.values() if v)
        total_features = len(features)
        
        return min(1.0, feature_count / total_features)
    
    def _estimate_function_count(self, bytecode: str) -> int:
        """估算函数数量（通过 JUMPDEST 数量）"""
        if not bytecode:
            return 0
        return bytecode.lower().count('5b')  # JUMPDEST opcode
    
    def update_historical_pattern(self, code_hash: str, risk_score: float):
        """更新历史模式"""
        self.historical_patterns[code_hash] = risk_score


# 集成到 Scanner
def integrate_ml_scorer():
    """集成 ML 评分器到 Scanner"""
    from src.scanner import Scanner
    
    Scanner._ml_scorer = MLRiskScorer()
    
    original_scan = Scanner.scan
    
    def ml_enhanced_scan(self, address: str, use_ai: bool = True, save: bool = True) -> dict:
        """ML 增强扫描"""
        report = original_scan(self, address, use_ai, save)
        
        # ML 评分
        ml_result = self._ml_scorer.score(report)
        
        # 融合评分（原始分 70% + ML 分 30%）
        original_score = report['risk_score']
        ml_score = ml_result['risk_score']
        
        report['risk_score'] = int(original_score * 0.7 + ml_score * 0.3)
        report['ml_confidence'] = ml_result['confidence']
        report['ml_breakdown'] = ml_result['breakdown']
        
        log.info(f"  🤖 ML 评分: {ml_score} (置信度: {ml_result['confidence']:.2f})")
        
        return report
    
    Scanner.scan = ml_enhanced_scan
    log.info("✅ Scanner 已集成 ML 评分器")
