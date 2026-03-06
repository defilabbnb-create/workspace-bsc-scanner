"""
代码指纹去重系统 - Fuzzy Hash + 相似度检测
"""
import logging
import hashlib
from typing import Dict, List, Optional, Tuple
import re

log = logging.getLogger(__name__)


class CodeFingerprintIndex:
    """代码指纹索引 - 快速相似度检测"""
    
    def __init__(self):
        self.index = {}  # {fingerprint: metadata}
        self.fuzzy_index = {}  # {fuzzy_hash: [fingerprints]}
    
    def add(self, bytecode: str, metadata: Dict) -> str:
        """
        添加代码指纹
        
        Args:
            bytecode: 合约字节码
            metadata: {
                'address': 合约地址,
                'scan_result': 扫描结果,
                'timestamp': 时间戳
            }
        
        Returns:
            fingerprint: 代码指纹
        """
        # 生成精确指纹
        fingerprint = self._generate_fingerprint(bytecode)
        
        # 生成模糊哈希
        fuzzy_hash = self._generate_fuzzy_hash(bytecode)
        
        # 存储
        self.index[fingerprint] = {
            'metadata': metadata,
            'fuzzy_hash': fuzzy_hash,
            'bytecode_length': len(bytecode)
        }
        
        # 更新模糊索引
        if fuzzy_hash not in self.fuzzy_index:
            self.fuzzy_index[fuzzy_hash] = []
        self.fuzzy_index[fuzzy_hash].append(fingerprint)
        
        log.debug(f"添加指纹: {fingerprint[:16]}... (模糊: {fuzzy_hash[:16]}...)")
        
        return fingerprint
    
    def search_similar(self, bytecode: str, threshold: float = 0.95) -> List[Dict]:
        """
        查找相似代码
        
        Args:
            bytecode: 待查询的字节码
            threshold: 相似度阈值 (0-1)
        
        Returns:
            [
                {
                    'fingerprint': 指纹,
                    'similarity': 相似度,
                    'metadata': 元数据
                }
            ]
        """
        # 生成查询指纹
        query_fingerprint = self._generate_fingerprint(bytecode)
        query_fuzzy = self._generate_fuzzy_hash(bytecode)
        
        # 1. 精确匹配
        if query_fingerprint in self.index:
            return [{
                'fingerprint': query_fingerprint,
                'similarity': 1.0,
                'metadata': self.index[query_fingerprint]['metadata']
            }]
        
        # 2. 模糊匹配
        candidates = []
        
        # 查找相同模糊哈希的代码
        if query_fuzzy in self.fuzzy_index:
            for fp in self.fuzzy_index[query_fuzzy]:
                similarity = self._calculate_similarity(
                    bytecode,
                    self.index[fp]['metadata'].get('bytecode', '')
                )
                
                if similarity >= threshold:
                    candidates.append({
                        'fingerprint': fp,
                        'similarity': similarity,
                        'metadata': self.index[fp]['metadata']
                    })
        
        # 3. 全局搜索（如果没有找到足够相似的）
        if not candidates:
            for fp, data in self.index.items():
                # 快速过滤：长度差异过大直接跳过
                length_diff = abs(len(bytecode) - data['bytecode_length'])
                if length_diff > len(bytecode) * 0.1:  # 长度差异 > 10%
                    continue
                
                similarity = self._calculate_similarity(
                    bytecode,
                    data['metadata'].get('bytecode', '')
                )
                
                if similarity >= threshold:
                    candidates.append({
                        'fingerprint': fp,
                        'similarity': similarity,
                        'metadata': data['metadata']
                    })
        
        # 按相似度排序
        candidates.sort(key=lambda x: x['similarity'], reverse=True)
        
        return candidates[:10]  # 返回 Top 10
    
    def _generate_fingerprint(self, bytecode: str) -> str:
        """生成精确指纹（SHA256）"""
        return hashlib.sha256(bytecode.encode()).hexdigest()
    
    def _generate_fuzzy_hash(self, bytecode: str) -> str:
        """
        生成模糊哈希（忽略常量、地址等）
        
        策略：
        1. 提取操作码序列（忽略 PUSH 后的数据）
        2. 归一化地址/常量
        3. 计算哈希
        """
        # 提取操作码（忽略 PUSH 数据）
        opcodes = []
        i = 0
        bytecode_lower = bytecode.lower()
        
        while i < len(bytecode_lower):
            opcode = bytecode_lower[i:i+2]
            opcodes.append(opcode)
            
            # PUSH1-PUSH32 (0x60-0x7f)
            if opcode >= '60' and opcode <= '7f':
                push_size = int(opcode, 16) - 0x5f
                i += 2 + push_size * 2  # 跳过 PUSH 数据
            else:
                i += 2
        
        # 操作码序列哈希
        opcode_seq = ''.join(opcodes)
        return hashlib.md5(opcode_seq.encode()).hexdigest()
    
    def _calculate_similarity(self, bytecode1: str, bytecode2: str) -> float:
        """
        计算两个字节码的相似度
        
        使用 Jaccard 相似度（基于 n-gram）
        """
        if not bytecode1 or not bytecode2:
            return 0.0
        
        # 生成 4-gram
        ngrams1 = self._generate_ngrams(bytecode1, n=4)
        ngrams2 = self._generate_ngrams(bytecode2, n=4)
        
        # Jaccard 相似度
        intersection = len(ngrams1 & ngrams2)
        union = len(ngrams1 | ngrams2)
        
        if union == 0:
            return 0.0
        
        return intersection / union
    
    def _generate_ngrams(self, text: str, n: int = 4) -> set:
        """生成 n-gram 集合"""
        return set(text[i:i+n] for i in range(len(text) - n + 1))
    
    def get_stats(self) -> Dict:
        """获取索引统计"""
        return {
            'total_contracts': len(self.index),
            'unique_fuzzy_hashes': len(self.fuzzy_index),
            'avg_cluster_size': (
                sum(len(v) for v in self.fuzzy_index.values()) / len(self.fuzzy_index)
                if self.fuzzy_index else 0
            )
        }


class IncrementalAnalyzer:
    """增量分析器 - 复用相似代码的分析结果"""
    
    def __init__(self, fingerprint_index: CodeFingerprintIndex):
        self.index = fingerprint_index
    
    async def analyze(self, bytecode: str, full_analyzer) -> Dict:
        """
        增量分析
        
        Args:
            bytecode: 待分析字节码
            full_analyzer: 完整分析器（callable）
        
        Returns:
            分析结果
        """
        # 1. 查找相似代码
        similar = self.index.search_similar(bytecode, threshold=0.95)
        
        if similar:
            best_match = similar[0]
            similarity = best_match['similarity']
            
            log.info(f"🔍 发现相似代码: 相似度 {similarity:.2%}")
            
            if similarity >= 0.98:
                # 极高相似度，直接复用结果
                log.info("✅ 复用分析结果（相似度 >= 98%）")
                cached_result = best_match['metadata'].get('scan_result')
                
                if cached_result:
                    return {
                        **cached_result,
                        'from_cache': True,
                        'similarity': similarity
                    }
            
            elif similarity >= 0.95:
                # 高相似度，增量分析（只分析差异）
                log.info("🔄 增量分析（相似度 95-98%）")
                return await self._incremental_analysis(
                    bytecode,
                    best_match,
                    full_analyzer
                )
        
        # 2. 全新代码，完整分析
        log.info("🆕 全新代码，执行完整分析")
        result = await full_analyzer(bytecode)
        
        # 3. 添加到索引
        self.index.add(bytecode, {
            'bytecode': bytecode,
            'scan_result': result,
            'timestamp': None  # 由调用者填充
        })
        
        return {
            **result,
            'from_cache': False
        }
    
    async def _incremental_analysis(
        self,
        bytecode: str,
        similar_match: Dict,
        full_analyzer
    ) -> Dict:
        """增量分析（只分析差异部分）"""
        
        # 获取缓存结果
        cached_result = similar_match['metadata'].get('scan_result', {})
        
        # 提取差异
        diff = self._extract_diff(
            bytecode,
            similar_match['metadata'].get('bytecode', '')
        )
        
        if not diff:
            # 无明显差异，直接复用
            return {
                **cached_result,
                'from_cache': True,
                'similarity': similar_match['similarity']
            }
        
        # 只分析差异部分（简化版：重新完整分析）
        # TODO: 实现真正的增量分析
        result = await full_analyzer(bytecode)
        
        return {
            **result,
            'from_cache': False,
            'incremental': True,
            'similarity': similar_match['similarity']
        }
    
    def _extract_diff(self, bytecode1: str, bytecode2: str) -> List[str]:
        """提取两个字节码的差异"""
        # 简化版：返回长度差异
        diff_length = abs(len(bytecode1) - len(bytecode2))
        
        if diff_length < len(bytecode1) * 0.05:  # 差异 < 5%
            return []
        
        return [f"长度差异: {diff_length} 字节"]
