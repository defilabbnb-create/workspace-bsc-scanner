"""
主编排器 - 协调所有智能体的执行
"""
import asyncio
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime

from ..agents.base_agent import BaseAgent, AgentResult, AgentStatus
from ..agents.planning_agent import PlanningAgent
from ..agents.synthesis_agent import SynthesisAgent
from ..agents.static_agent import StaticAgent
from ..agents.bytecode_agent import BytecodeAgent
from ..agents.ai_agent import AIAgent
from ..agents.dapp_agent import DAppAgent
from ..agents.poa_agent import PoAAgent

log = logging.getLogger(__name__)


@dataclass
class ExecutionPlan:
    """执行计划"""
    contract_address: str
    contract_type: str
    agents: List[BaseAgent]
    parallel_groups: List[List[BaseAgent]]
    estimated_duration: float
    capability_coverage: Dict[str, bool]
    degraded_flags: List[str]


class MasterOrchestrator:
    """主编排器"""

    def __init__(self):
        """初始化主编排器"""
        self.planning_agent = PlanningAgent()
        self.synthesis_agent = SynthesisAgent()
        self.execution_history: List[Dict] = []
        self.agent_registry = {
            'StaticAgent': StaticAgent,
            'BytecodeAgent': BytecodeAgent,
            'AIAgent': AIAgent,
            'DAppAgent': DAppAgent,
            'PoAAgent': PoAAgent,
        }

    def _build_execution_plan(self, plan_data: Any) -> ExecutionPlan:
        """将 PlanningAgent 的字符串计划解析为可执行计划"""
        agent_instances = [self.agent_registry[name]() for name in plan_data.agents if name in self.agent_registry]
        parallel_groups: List[List[BaseAgent]] = []
        for group in plan_data.parallel_groups:
            instances = [self.agent_registry[name]() for name in group if name in self.agent_registry]
            if instances:
                parallel_groups.append(instances)
        return ExecutionPlan(
            contract_address=plan_data.contract_address,
            contract_type=plan_data.contract_type,
            agents=agent_instances,
            parallel_groups=parallel_groups,
            estimated_duration=plan_data.estimated_duration,
            capability_coverage=getattr(plan_data, 'capability_coverage', {}),
            degraded_flags=getattr(plan_data, 'degraded_flags', []),
        )

    async def orchestrate(
        self,
        address: str,
        network: str = "bsc_mainnet",
        enable_ai: bool = True,
        enable_poa: bool = True,
        monitor_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        start_time = datetime.now()

        log.info(f"🚀 开始编排分析: {address}")
        log.info(f"   网络: {network}")
        log.info(f"   AI: {'启用' if enable_ai else '禁用'}")
        log.info(f"   PoA: {'启用' if enable_poa else '禁用'}")

        context = {
            'address': address,
            'network': network,
            'enable_ai': enable_ai,
            'enable_poa': enable_poa,
            'start_time': start_time,
            'monitor_context': monitor_context or {}
        }

        plan_result = await self.planning_agent.execute(context)

        if plan_result.status != AgentStatus.COMPLETED:
            log.error(f"规划失败: {plan_result.error}")
            return self._create_error_report(address, "规划失败", plan_result.error)

        execution_plan = self._build_execution_plan(plan_result.metadata['execution_plan'])
        contract_info = plan_result.metadata.get('contract_info', {})
        contract_type = plan_result.metadata.get('contract_type', 'unknown')

        context.update({
            'contract_info': contract_info,
            'contract_type': contract_type,
            'capability_coverage': plan_result.metadata.get('capability_coverage', execution_plan.capability_coverage),
            'degraded_flags': plan_result.metadata.get('degraded_flags', execution_plan.degraded_flags),
            'priority_level': self._resolve_priority(plan_result, monitor_context),
            'priority_reason': self._resolve_priority_reason(monitor_context),
            'interrupts_background_jobs': self._should_interrupt_background_jobs(monitor_context),
        })

        log.info(f"   ✅ 规划完成")
        log.info(f"   合约类型: {execution_plan.contract_type}")
        log.info(f"   智能体数量: {len(execution_plan.agents)}")
        log.info(f"   预计耗时: {execution_plan.estimated_duration:.1f}s")

        all_results = []
        for i, agent_group in enumerate(execution_plan.parallel_groups, 1):
            log.info(f"\n   批次 {i}/{len(execution_plan.parallel_groups)}")
            log.info(f"   智能体: {[a.name for a in agent_group]}")
            tasks = [agent.execute(context) for agent in agent_group]
            group_results = await asyncio.gather(*tasks, return_exceptions=True)
            for j, result in enumerate(group_results):
                if isinstance(result, Exception):
                    log.error(f"   ❌ {agent_group[j].name} 异常: {result}")
                    all_results.append(AgentResult(
                        agent_name=agent_group[j].name,
                        status=AgentStatus.FAILED,
                        findings=[],
                        metadata={},
                        duration=0,
                        error=str(result)
                    ))
                else:
                    status_icon = "✅" if result.status == AgentStatus.COMPLETED else "❌"
                    log.info(f"   {status_icon} {result.agent_name} - {result.duration:.2f}s - {len(result.findings)} 发现")
                    all_results.append(result)

        synthesis_context = {
            **context,
            'agent_results': all_results,
            'execution_plan': execution_plan
        }
        synthesis_result = await self.synthesis_agent.execute(synthesis_context)

        if synthesis_result.status != AgentStatus.COMPLETED:
            log.error(f"综合失败: {synthesis_result.error}")
            return self._create_error_report(address, "综合失败", synthesis_result.error)

        final_report = synthesis_result.metadata['final_report']
        end_time = datetime.now()
        total_duration = (end_time - start_time).total_seconds()

        log.info(f"\n✅ 分析完成！")
        log.info(f"   总耗时: {total_duration:.2f}s")
        log.info(f"   风险分数: {final_report['risk_score']}/100")
        log.info(f"   风险等级: {final_report['risk_level']}")
        log.info(f"   发现漏洞: {final_report['total_findings']} 个")

        self._record_execution(address, execution_plan, all_results, total_duration)
        return final_report

    def _create_error_report(self, address: str, error_type: str, error_message: Optional[str]) -> Dict[str, Any]:
        return {
            'address': address,
            'status': 'error',
            'error_type': error_type,
            'error_message': error_message,
            'timestamp': datetime.now().isoformat(),
            'risk_score': 0,
            'risk_level': 'UNKNOWN',
            'total_findings': 0,
            'findings': []
        }

    def _record_execution(self, address: str, plan: ExecutionPlan, results: List[AgentResult], duration: float):
        self.execution_history.append({
            'address': address,
            'contract_type': plan.contract_type,
            'agents_used': [a.name for a in plan.agents],
            'total_duration': duration,
            'agent_results': [
                {
                    'name': r.agent_name,
                    'status': r.status.value,
                    'duration': r.duration,
                    'findings_count': len(r.findings)
                }
                for r in results
            ],
            'timestamp': datetime.now().isoformat()
        })

    def _resolve_priority(self, plan_result: AgentResult, monitor_context: Optional[Dict[str, Any]]) -> str:
        monitor_context = monitor_context or {}
        balance_bnb = float(monitor_context.get('balance_bnb', 0) or 0)
        is_new_contract = bool(monitor_context.get('is_new_contract', False))

        if is_new_contract and balance_bnb >= 100:
            return 'TOP_PRIORITY'

        execution_plan = plan_result.metadata.get('execution_plan')
        if execution_plan and getattr(execution_plan, 'priority_level', None):
            return execution_plan.priority_level
        return 'NORMAL'

    def _resolve_priority_reason(self, monitor_context: Optional[Dict[str, Any]]) -> str:
        monitor_context = monitor_context or {}
        balance_bnb = float(monitor_context.get('balance_bnb', 0) or 0)
        is_new_contract = bool(monitor_context.get('is_new_contract', False))
        if is_new_contract and balance_bnb >= 100:
            return f'monitor_detected_new_contract_with_balance_{balance_bnb:.4f}_bnb'
        return monitor_context.get('reason', '')

    def _should_interrupt_background_jobs(self, monitor_context: Optional[Dict[str, Any]]) -> bool:
        monitor_context = monitor_context or {}
        balance_bnb = float(monitor_context.get('balance_bnb', 0) or 0)
        is_new_contract = bool(monitor_context.get('is_new_contract', False))
        return bool(is_new_contract and balance_bnb >= 100)

    def get_statistics(self) -> Dict[str, Any]:
        if not self.execution_history:
            return {'total_executions': 0}
        total = len(self.execution_history)
        avg_duration = sum(e['total_duration'] for e in self.execution_history) / total
        contract_types = {}
        for e in self.execution_history:
            ct = e['contract_type']
            contract_types[ct] = contract_types.get(ct, 0) + 1
        return {
            'total_executions': total,
            'average_duration': avg_duration,
            'contract_types': contract_types,
            'last_execution': self.execution_history[-1]['timestamp']
        }
