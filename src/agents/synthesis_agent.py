"""
综合智能体 - 聚合所有智能体结果并生成最终报告
"""
import logging
from typing import Dict, List, Any
from datetime import datetime

from .base_agent import AnalysisAgent, AgentResult, AgentStatus, AgentPriority

log = logging.getLogger(__name__)


class SynthesisAgent(AnalysisAgent):
    """综合智能体 - 结果聚合与报告生成"""
    
    def __init__(self):
        super().__init__(
            name="SynthesisAgent",
            priority=AgentPriority.CRITICAL,
            timeout=60,
            enable_cache=False  # 综合结果不缓存
        )
    
    async def analyze(self, context: Dict[str, Any]) -> AgentResult:
        """
        综合所有智能体结果
        
        Args:
            context: 包含 agent_results, contract_info
        
        Returns:
            AgentResult 包含最终报告
        """
        agent_results: List[AgentResult] = context.get('agent_results', [])
        contract_info = context.get('contract_info', {})
        
        if not agent_results:
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.FAILED,
                findings=[],
                metadata={},
                duration=0,
                error="无智能体结果"
            )
        
        log.info(f"[{self.name}] 综合 {len(agent_results)} 个智能体结果...")
        
        # 1. 聚合所有发现
        all_findings = []
        for result in agent_results:
            if result.status == AgentStatus.COMPLETED:
                all_findings.extend(result.findings)
        
        # 2. 去重
        unique_findings = self._deduplicate_findings(all_findings)
        
        # 3. 优先级排序
        sorted_findings = self._prioritize_findings(unique_findings)
        
        # 4. 风险评分
        risk_score = self._calculate_risk_score(sorted_findings)
        risk_level = self._get_risk_level(risk_score)
        
        capability_coverage = context.get('capability_coverage', {})
        degraded_flags = context.get('degraded_flags', [])
        priority_level = context.get('priority_level', 'NORMAL')
        priority_reason = context.get('priority_reason', '')
        interrupts_background_jobs = context.get('interrupts_background_jobs', False)

        # 5. 生成最终报告
        severity_breakdown = self._get_severity_breakdown(sorted_findings)
        final_report = {
            'address': contract_info.get('address', ''),
            'network': contract_info.get('network', 'bsc_mainnet'),
            'timestamp': datetime.now().isoformat(),
            'risk_score': risk_score,
            'risk_level': risk_level,
            'total_findings': len(sorted_findings),
            'findings': sorted_findings,
            'severity_breakdown': severity_breakdown,
            'summary': severity_breakdown,
            'agent_summary': self._get_agent_summary(agent_results),
            'recommendations': self._generate_recommendations(sorted_findings),
            'capability_coverage': capability_coverage,
            'degraded_flags': degraded_flags,
            'priority_level': priority_level,
            'priority_reason': priority_reason,
            'interrupts_background_jobs': interrupts_background_jobs,
            'validated_in_anvil': self._bool_from_agent_metadata(agent_results, 'validated_in_anvil'),
            'local_repro_ready': self._bool_from_agent_metadata(agent_results, 'local_repro_ready'),
            'manual_security_review_required': self._bool_from_agent_metadata(agent_results, 'manual_security_review_required'),
            'foundry_test_generated': self._bool_from_agent_metadata(agent_results, 'foundry_test_generated'),
        }
        
        log.info(f"[{self.name}] 综合完成")
        log.info(f"   风险分数: {risk_score}/100")
        log.info(f"   风险等级: {risk_level}")
        log.info(f"   发现漏洞: {len(sorted_findings)} 个")
        
        return AgentResult(
            agent_name=self.name,
            status=AgentStatus.COMPLETED,
            findings=sorted_findings,
            metadata={'final_report': final_report},
            duration=0
        )
    
    def _deduplicate_findings(self, findings: List[Dict]) -> List[Dict]:
        """
        去重发现
        
        Args:
            findings: 原始发现列表
        
        Returns:
            去重后的发现列表
        """
        seen = set()
        unique = []
        
        for finding in findings:
            # 使用 rule_id + severity 作为唯一键
            key = f"{finding.get('rule_id', '')}:{finding.get('severity', '')}"
            
            if key not in seen:
                seen.add(key)
                unique.append(finding)
        
        return unique
    
    def _prioritize_findings(self, findings: List[Dict]) -> List[Dict]:
        """
        优先级排序
        
        Args:
            findings: 发现列表
        
        Returns:
            排序后的发现列表
        """
        severity_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3, 'informational': 4}
        
        return sorted(
            findings,
            key=lambda f: severity_order.get(f.get('severity', 'low'), 5)
        )
    
    def _calculate_risk_score(self, findings: List[Dict]) -> int:
        """
        计算风险分数
        
        Args:
            findings: 发现列表
        
        Returns:
            风险分数（0-100）
        """
        severity_scores = {
            'critical': 25,
            'high': 15,
            'medium': 8,
            'low': 3,
            'informational': 1
        }
        
        total_score = sum(
            severity_scores.get(f.get('severity', 'low'), 0)
            for f in findings
        )
        
        return min(100, total_score)
    
    def _get_risk_level(self, risk_score: int) -> str:
        """
        获取风险等级
        
        Args:
            risk_score: 风险分数
        
        Returns:
            风险等级
        """
        if risk_score >= 75:
            return 'CRITICAL'
        elif risk_score >= 50:
            return 'HIGH'
        elif risk_score >= 25:
            return 'MEDIUM'
        elif risk_score > 0:
            return 'LOW'
        else:
            return 'SAFE'
    
    def _get_severity_breakdown(self, findings: List[Dict]) -> Dict[str, int]:
        """
        获取严重性分布
        
        Args:
            findings: 发现列表
        
        Returns:
            严重性统计
        """
        breakdown = {
            'critical': 0,
            'high': 0,
            'medium': 0,
            'low': 0,
            'informational': 0
        }
        
        for finding in findings:
            severity = finding.get('severity', 'low')
            breakdown[severity] = breakdown.get(severity, 0) + 1
        
        return breakdown
    
    def _bool_from_agent_metadata(self, agent_results: List[AgentResult], key: str) -> bool:
        return any(bool(result.metadata.get(key)) for result in agent_results)

    def _get_agent_summary(self, agent_results: List[AgentResult]) -> Dict[str, Any]:
        """
        获取智能体执行摘要
        
        Args:
            agent_results: 智能体结果列表
        
        Returns:
            执行摘要
        """
        summary = {}
        
        for result in agent_results:
            summary[result.agent_name] = {
                'status': result.status.value,
                'findings_count': len(result.findings),
                'duration': result.duration,
                'error': result.error
            }
        
        return summary
    
    def _generate_recommendations(self, findings: List[Dict]) -> List[str]:
        """
        生成修复建议
        
        Args:
            findings: 发现列表
        
        Returns:
            建议列表
        """
        recommendations = []
        
        # 提取所有建议
        for finding in findings:
            rec = finding.get('recommendation', '')
            if rec and rec not in recommendations:
                recommendations.append(rec)
        
        # 限制数量
        return recommendations[:10]


# 使用示例
if __name__ == "__main__":
    import asyncio
    
    async def main():
        agent = SynthesisAgent()
        
        # 模拟智能体结果
        mock_results = [
            AgentResult(
                agent_name="StaticAgent",
                status=AgentStatus.COMPLETED,
                findings=[
                    {'rule_id': 'reentrancy', 'severity': 'critical', 'recommendation': '使用 ReentrancyGuard'}
                ],
                metadata={},
                duration=5.0
            ),
            AgentResult(
                agent_name="AIAgent",
                status=AgentStatus.COMPLETED,
                findings=[
                    {'rule_id': 'access_control', 'severity': 'high', 'recommendation': '添加权限检查'}
                ],
                metadata={},
                duration=10.0
            )
        ]
        
        context = {
            'agent_results': mock_results,
            'contract_info': {
                'address': '0x123...',
                'network': 'bsc_mainnet'
            }
        }
        
        result = await agent.execute(context)
        
        report = result.metadata['final_report']
        print(f"风险分数: {report['risk_score']}")
        print(f"风险等级: {report['risk_level']}")
        print(f"发现漏洞: {report['total_findings']} 个")
    
    asyncio.run(main())
