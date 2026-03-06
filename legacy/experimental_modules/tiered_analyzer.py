"""
分层分析器 - Tier 1/2/3 快慢分离
"""
import asyncio
import logging
from typing import Dict
from datetime import datetime

log = logging.getLogger(__name__)


class TieredAnalyzer:
    """分层分析器 - 快慢分离，按风险等级分配资源"""
    
    def __init__(
        self,
        quick_scanner,
        medium_scanner,
        deep_scanner
    ):
        self.quick_scanner = quick_scanner
        self.medium_scanner = medium_scanner
        self.deep_scanner = deep_scanner
        
        # 统计
        self.stats = {
            'tier1_count': 0,
            'tier2_count': 0,
            'tier3_count': 0,
            'tier1_time': 0,
            'tier2_time': 0,
            'tier3_time': 0,
        }
    
    async def analyze(self, contract_data: Dict) -> Dict:
        """
        分层分析
        
        流程:
        1. Tier 1: 快速扫描 (< 1s) - Opcode 模式匹配
        2. Tier 2: 中度分析 (< 10s) - 静态分析 + 反编译
        3. Tier 3: 深度分析 (< 60s) - 122B 语义分析 + PoA 生成
        
        Args:
            contract_data: {
                'address': 合约地址,
                'bytecode': 字节码,
                'source_code': 源码（可选）,
                'metadata': 元数据
            }
        
        Returns:
            完整分析结果
        """
        address = contract_data.get('address', '?')
        
        # Tier 1: 快速扫描
        log.info(f"[Tier 1] 快速扫描: {address[:10]}...")
        tier1_start = datetime.now()
        
        tier1_result = await self._tier1_quick_scan(contract_data)
        
        tier1_time = (datetime.now() - tier1_start).total_seconds()
        self.stats['tier1_count'] += 1
        self.stats['tier1_time'] += tier1_time
        
        log.info(f"[Tier 1] 完成: {tier1_time:.2f}s, 风险 {tier1_result['risk_score']}")
        
        # 低风险，直接返回
        if tier1_result['risk_score'] < 50:
            return {
                **tier1_result,
                'tier': 1,
                'analysis_time': tier1_time
            }
        
        # Tier 2: 中度分析
        log.info(f"[Tier 2] 中度分析: {address[:10]}...")
        tier2_start = datetime.now()
        
        tier2_result = await self._tier2_medium_scan(contract_data, tier1_result)
        
        tier2_time = (datetime.now() - tier2_start).total_seconds()
        self.stats['tier2_count'] += 1
        self.stats['tier2_time'] += tier2_time
        
        log.info(f"[Tier 2] 完成: {tier2_time:.2f}s, 风险 {tier2_result['risk_score']}")
        
        # 中等风险，返回
        if tier2_result['risk_score'] < 80:
            return {
                **tier2_result,
                'tier': 2,
                'analysis_time': tier1_time + tier2_time
            }
        
        # Tier 3: 深度分析
        log.info(f"[Tier 3] 深度分析: {address[:10]}...")
        tier3_start = datetime.now()
        
        tier3_result = await self._tier3_deep_scan(contract_data, tier2_result)
        
        tier3_time = (datetime.now() - tier3_start).total_seconds()
        self.stats['tier3_count'] += 1
        self.stats['tier3_time'] += tier3_time
        
        log.info(f"[Tier 3] 完成: {tier3_time:.2f}s, 风险 {tier3_result['risk_score']}")
        
        return {
            **tier3_result,
            'tier': 3,
            'analysis_time': tier1_time + tier2_time + tier3_time
        }
    
    async def _tier1_quick_scan(self, contract_data: Dict) -> Dict:
        """
        Tier 1: 快速扫描 (< 1s)
        
        - Opcode 模式匹配
        - 危险操作码检测
        - 字节码特征分析
        """
        bytecode = contract_data.get('bytecode', '')
        
        findings = []
        risk_score = 0
        
        # 危险操作码检测
        dangerous_opcodes = {
            'ff': ('SELFDESTRUCT', 30),
            'f4': ('DELEGATECALL', 25),
            'f5': ('CREATE2', 20),
            'f1': ('CALL with value', 15),
        }
        
        bytecode_lower = bytecode.lower()
        
        for opcode, (name, weight) in dangerous_opcodes.items():
            if opcode in bytecode_lower:
                risk_score += weight
                findings.append({
                    'rule_id': f'opcode_{opcode}',
                    'severity': 'high' if weight >= 25 else 'medium',
                    'description': f'检测到危险操作码: {name}',
                    'line': '',
                    'code': opcode,
                    'recommendation': f'审查 {name} 的使用'
                })
        
        # 代理合约模式
        if '3d3d3d3d' in bytecode_lower:
            risk_score += 15
            findings.append({
                'rule_id': 'proxy_pattern',
                'severity': 'medium',
                'description': '检测到代理合约模式',
                'line': '',
                'code': '3d3d3d3d',
                'recommendation': '验证代理实现地址'
            })
        
        return {
            'address': contract_data.get('address'),
            'risk_score': min(100, risk_score),
            'risk_level': self._get_risk_level(risk_score),
            'findings': findings,
            'total_findings': len(findings),
            'tier': 1
        }
    
    async def _tier2_medium_scan(self, contract_data: Dict, tier1_result: Dict) -> Dict:
        """
        Tier 2: 中度分析 (< 10s)
        
        - 静态分析
        - 反编译
        - 模式匹配
        """
        # 调用中度扫描器
        result = await self.medium_scanner(contract_data)
        
        # 合并 Tier 1 结果
        combined_findings = tier1_result['findings'] + result.get('findings', [])
        
        # 重新计算风险评分
        critical_count = sum(1 for f in combined_findings if f.get('severity') == 'critical')
        high_count = sum(1 for f in combined_findings if f.get('severity') == 'high')
        medium_count = sum(1 for f in combined_findings if f.get('severity') == 'medium')
        
        risk_score = critical_count * 30 + high_count * 15 + medium_count * 5
        
        return {
            **result,
            'risk_score': min(100, risk_score),
            'risk_level': self._get_risk_level(risk_score),
            'findings': combined_findings,
            'total_findings': len(combined_findings),
            'tier': 2
        }
    
    async def _tier3_deep_scan(self, contract_data: Dict, tier2_result: Dict) -> Dict:
        """
        Tier 3: 深度分析 (< 60s)
        
        - 122B 语义分析
        - PoA 自动生成
        - 跨合约关联审计
        """
        # 调用深度扫描器
        result = await self.deep_scanner(contract_data)
        
        # 合并 Tier 2 结果
        combined_findings = tier2_result['findings'] + result.get('findings', [])
        
        # 去重
        unique_findings = self._deduplicate_findings(combined_findings)
        
        # 重新计算风险评分
        critical_count = sum(1 for f in unique_findings if f.get('severity') == 'critical')
        high_count = sum(1 for f in unique_findings if f.get('severity') == 'high')
        medium_count = sum(1 for f in unique_findings if f.get('severity') == 'medium')
        
        risk_score = critical_count * 30 + high_count * 15 + medium_count * 5
        
        return {
            **result,
            'risk_score': min(100, risk_score),
            'risk_level': self._get_risk_level(risk_score),
            'findings': unique_findings,
            'total_findings': len(unique_findings),
            'critical_count': critical_count,
            'high_count': high_count,
            'medium_count': medium_count,
            'tier': 3
        }
    
    def _get_risk_level(self, score: int) -> str:
        """获取风险等级"""
        if score >= 80:
            return 'critical'
        elif score >= 60:
            return 'high'
        elif score >= 40:
            return 'medium'
        else:
            return 'low'
    
    def _deduplicate_findings(self, findings: list) -> list:
        """去重发现"""
        seen = set()
        unique = []
        
        for finding in findings:
            key = (
                finding.get('rule_id'),
                finding.get('description'),
                finding.get('line')
            )
            
            if key not in seen:
                seen.add(key)
                unique.append(finding)
        
        return unique
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        total = self.stats['tier1_count']
        
        if total == 0:
            return self.stats
        
        return {
            **self.stats,
            'tier1_avg_time': self.stats['tier1_time'] / self.stats['tier1_count'] if self.stats['tier1_count'] else 0,
            'tier2_avg_time': self.stats['tier2_time'] / self.stats['tier2_count'] if self.stats['tier2_count'] else 0,
            'tier3_avg_time': self.stats['tier3_time'] / self.stats['tier3_count'] if self.stats['tier3_count'] else 0,
            'tier2_rate': self.stats['tier2_count'] / total,
            'tier3_rate': self.stats['tier3_count'] / total,
        }
