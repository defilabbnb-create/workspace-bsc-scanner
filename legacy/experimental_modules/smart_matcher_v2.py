"""
智能匹配引擎 v2.0 - 多策略匹配
"""
import logging
from typing import Dict, List, Optional
import math

log = logging.getLogger(__name__)


class SmartMatcherV2:
    """智能匹配引擎 v2.0"""
    
    def __init__(self, kb_v2):
        self.kb = kb_v2
        self.feature_extractor = None  # 延迟导入
    
    def match_all(self, contract_data: Dict) -> List[Dict]:
        """匹配所有漏洞"""
        
        # 提取特征
        if not self.feature_extractor:
            from src.multi_level_features import MultiLevelFeatureExtractor
            self.feature_extractor = MultiLevelFeatureExtractor()
        
        features = self.feature_extractor.extract_all(contract_data)
        
        # 匹配每个漏洞
        matches = []
        
        for vuln in self.kb.vulnerabilities.values():
            match_result = self.match(features, vuln)
            
            if match_result and match_result['confidence'] >= 0.5:
                matches.append(match_result)
        
        # 按置信度排序
        matches.sort(key=lambda x: x['confidence'], reverse=True)
        
        return matches
    
    def match(self, features: Dict, vulnerability) -> Optional[Dict]:
        """
        多策略匹配
        
        策略:
        1. 精确匹配（快速过滤）
        2. 模糊匹配（容错）
        3. 语义匹配（深度理解）
        4. 组合匹配（复杂模式）
        """
        
        # 1. 精确匹配
        exact_score = self.exact_match(features, vulnerability)
        
        if exact_score < 0.3:
            return None  # 快速过滤
        
        # 2. 模糊匹配
        fuzzy_score = self.fuzzy_match(features, vulnerability)
        
        # 3. 语义匹配
        semantic_score = self.semantic_match(features, vulnerability)
        
        # 4. 组合匹配
        composite_score = self.composite_match(features, vulnerability)
        
        # 加权融合
        final_score = (
            exact_score * 0.3 +
            fuzzy_score * 0.2 +
            semantic_score * 0.3 +
            composite_score * 0.2
        )
        
        # 应用漏洞置信度
        final_score *= vulnerability.confidence
        
        return {
            'vulnerability_id': vulnerability.id,
            'vulnerability_name': vulnerability.name,
            'category': vulnerability.category,
            'severity': vulnerability.severity.base,
            'confidence': final_score,
            'match_details': {
                'exact': exact_score,
                'fuzzy': fuzzy_score,
                'semantic': semantic_score,
                'composite': composite_score
            },
            'trigger_deep_scan': final_score >= 0.7
        }
    
    def exact_match(self, features: Dict, vulnerability) -> float:
        """精确匹配 - 字节码特征"""
        l1_features = features.get('l1_bytecode', {})
        
        if not l1_features:
            return 0.0
        
        required_opcodes = vulnerability.bytecode_features.opcodes
        found_opcodes = l1_features.get('dangerous_opcodes', [])
        
        if not required_opcodes:
            return 0.0
        
        # 计算匹配率
        matches = sum(
            1 for opcode in required_opcodes
            if any(opcode.upper() in found.upper() for found in found_opcodes)
        )
        
        return matches / len(required_opcodes)
    
    def fuzzy_match(self, features: Dict, vulnerability) -> float:
        """模糊匹配 - 序列模式"""
        l1_features = features.get('l1_bytecode', {})
        
        if not l1_features:
            return 0.0
        
        required_sequences = vulnerability.bytecode_features.sequences
        found_sequences = l1_features.get('opcode_sequences', [])
        
        if not required_sequences or not found_sequences:
            return 0.0
        
        # 简化版：检查是否有相似序列
        matches = 0
        for req_seq in required_sequences:
            for found_seq in found_sequences:
                if self._sequence_similarity(req_seq, found_seq) > 0.8:
                    matches += 1
                    break
        
        return min(1.0, matches / len(required_sequences))
    
    def _sequence_similarity(self, seq1: str, seq2: str) -> float:
        """计算序列相似度"""
        if not seq1 or not seq2:
            return 0.0
        
        # 简化版：Jaccard 相似度
        set1 = set(seq1[i:i+2] for i in range(0, len(seq1), 2))
        set2 = set(seq2[i:i+2] for i in range(0, len(seq2), 2))
        
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        return intersection / union if union > 0 else 0.0
    
    def semantic_match(self, features: Dict, vulnerability) -> float:
        """语义匹配 - 调用图和数据流"""
        l2_features = features.get('l2_semantic', {})
        
        if not l2_features:
            return 0.0
        
        required_call_graph = vulnerability.semantic_features.call_graph
        found_call_graph = l2_features.get('call_graph', [])
        
        if not required_call_graph:
            return 0.0
        
        # 检查调用图模式
        matches = sum(
            1 for pattern in required_call_graph
            if any(pattern in found for found in found_call_graph)
        )
        
        return matches / len(required_call_graph)
    
    def composite_match(self, features: Dict, vulnerability) -> float:
        """组合匹配 - 上下文要求"""
        l1_features = features.get('l1_bytecode', {})
        l2_features = features.get('l2_semantic', {})
        
        context = vulnerability.context
        
        # 检查必须存在的特征
        requires_score = 0.0
        if context.requires:
            found_count = 0
            for req in context.requires:
                # 简化检查
                if req in str(l1_features) or req in str(l2_features):
                    found_count += 1
            requires_score = found_count / len(context.requires)
        else:
            requires_score = 1.0
        
        # 检查必须不存在的特征
        excludes_score = 1.0
        if context.excludes:
            found_count = 0
            for exc in context.excludes:
                if exc in str(l1_features) or exc in str(l2_features):
                    found_count += 1
            excludes_score = 1.0 - (found_count / len(context.excludes))
        
        # 综合评分
        return (requires_score + excludes_score) / 2


class AdvancedMatcher:
    """高级匹配器 - 向量化匹配"""
    
    def __init__(self):
        self.vector_cache = {}
    
    def vectorize_features(self, features: Dict) -> List[float]:
        """特征向量化"""
        vector = []
        
        # L1: 字节码特征
        l1 = features.get('l1_bytecode', {})
        vector.append(l1.get('control_flow_complexity', 0) / 100)  # 归一化
        vector.append(l1.get('bytecode_size', 0) / 24000)  # 归一化
        vector.append(len(l1.get('dangerous_opcodes', [])) / 10)  # 归一化
        
        # L2: 语义特征
        l2 = features.get('l2_semantic', {})
        vector.append(len(l2.get('function_signatures', [])) / 50)  # 归一化
        vector.append(len(l2.get('call_graph', [])) / 10)  # 归一化
        
        return vector
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """余弦相似度"""
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
