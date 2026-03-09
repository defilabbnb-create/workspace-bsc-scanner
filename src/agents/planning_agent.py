"""
规划智能体 - 分析合约并制定执行计划
"""
import logging
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Any
from dataclasses import dataclass

from .base_agent import AnalysisAgent, AgentResult, AgentStatus, AgentPriority
from ..bsc_chain_v2 import BscChain
from ..dapp_classifier import DAppClassifier
from ..networks import Network

log = logging.getLogger(__name__)


def _resolve_slither_cmd() -> tuple[list[str], str]:
    """优先使用 venv 内 slither，可回退到 PATH，再回退到 python -m slither。"""
    slither_path = shutil.which('slither')
    if slither_path:
        return [slither_path], slither_path

    venv_slither = Path(sys.executable).with_name('slither')
    if venv_slither.exists():
        return [str(venv_slither)], str(venv_slither)

    return [sys.executable, '-m', 'slither'], f"{sys.executable} -m slither"


@dataclass
class ExecutionPlan:
    """执行计划"""
    contract_address: str
    contract_type: str
    has_source: bool
    agents: List[str]
    parallel_groups: List[List[str]]
    estimated_duration: float
    priority_level: str
    capability_coverage: Dict[str, bool]
    degraded_flags: List[str]


class PlanningAgent(AnalysisAgent):
    """规划智能体 - 分析合约类型并制定执行策略"""
    
    def __init__(self):
        super().__init__(
            name="PlanningAgent",
            priority=AgentPriority.CRITICAL,
            timeout=30,
            enable_cache=False
        )
        self.classifier = DAppClassifier()
        # 热路径缓存：避免重复链上调用
        self._contract_info_cache: Dict[str, Dict] = {}
        self._classification_cache: Dict[str, Dict] = {}
        self._slither_probe_cache: Dict[str, Any] | None = None
    
    async def analyze(self, context: Dict[str, Any]) -> AgentResult:
        """
        分析合约并生成执行计划
        
        Args:
            context: 包含 address, network, enable_ai, enable_poa
        
        Returns:
            AgentResult 包含执行计划
        """
        address = context['address']
        network_str = context.get('network', 'bsc_mainnet')
        enable_ai = context.get('enable_ai', True)
        enable_poa = context.get('enable_poa', True)
        
        # 1. 获取合约信息（带缓存）
        cache_key = f"{network_str}:{address}"
        
        if cache_key in self._contract_info_cache:
            contract_info = self._contract_info_cache[cache_key]
            log.debug(f"[Planning] 使用缓存的合约信息: {address[:10]}...")
        else:
            network = Network(network_str)
            chain = BscChain(network)
            contract_info = chain.get_contract_info(address)
            self._contract_info_cache[cache_key] = contract_info
        
        has_source = 'source' in contract_info
        has_bytecode = 'bytecode' in contract_info
        
        if not has_source and not has_bytecode:
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.FAILED,
                findings=[],
                metadata={},
                duration=0,
                error="无法获取合约代码"
            )
        
        # 2. 分类合约类型（带缓存）
        if has_bytecode:
            if cache_key in self._classification_cache:
                classification = self._classification_cache[cache_key]
                log.debug(f"[Planning] 使用缓存的分类结果: {address[:10]}...")
            else:
                classification = self.classifier.analyze_contract(
                    address,
                    contract_info['bytecode']
                )
                self._classification_cache[cache_key] = classification
            contract_type = classification['category']
        else:
            contract_type = 'unknown'
        
        # 3. 计算 capability / degraded mode
        slither_probe = self._detect_slither_capability()
        slither_available = bool(slither_probe.get('available', False))
        capability_coverage = {
            'has_source': has_source,
            'has_bytecode': has_bytecode,
            'ai_enabled': bool(enable_ai),
            'poa_enabled': bool(enable_poa),
            'slither_available': slither_available,
            'slither_version': slither_probe.get('version', ''),
            'slither_path': slither_probe.get('path', ''),
        }
        degraded_flags: List[str] = []

        if not has_source:
            degraded_flags.append('source_unavailable')
        if not enable_ai:
            degraded_flags.append('ai_disabled')
        if not enable_poa:
            degraded_flags.append('poa_disabled')
        if not slither_available:
            degraded_flags.append('slither_unavailable')
        
        # 4. 制定执行计划
        plan = self._create_execution_plan(
            address=address,
            contract_type=contract_type,
            has_source=has_source,
            enable_ai=enable_ai,
            enable_poa=enable_poa,
            capability_coverage=capability_coverage,
            degraded_flags=degraded_flags
        )
        
        log.info(f"[Planning] 合约类型: {contract_type}")
        log.info(f"[Planning] 源码: {'有' if has_source else '无'}")
        log.info(f"[Planning] 智能体: {len(plan.agents)} 个")
        log.info(f"[Planning] 并行批次: {len(plan.parallel_groups)} 批")
        
        return AgentResult(
            agent_name=self.name,
            status=AgentStatus.COMPLETED,
            findings=[],
            metadata={
                'execution_plan': plan,
                'contract_info': contract_info,
                'contract_type': contract_type,
                'capability_coverage': capability_coverage,
                'degraded_flags': degraded_flags,
            },
            duration=0
        )

    def _detect_slither_capability(self) -> Dict[str, Any]:
        """真实探测 Slither 是否可执行，并缓存结果。"""
        if self._slither_probe_cache is not None:
            return self._slither_probe_cache

        slither_cmd, slither_path = _resolve_slither_cmd()
        probe: Dict[str, Any] = {
            'available': False,
            'path': slither_path or '',
            'version': '',
        }

        try:
            result = subprocess.run(
                [*slither_cmd, '--version'],
                capture_output=True,
                text=True,
                timeout=5,
            )
            version_text = (result.stdout or result.stderr or '').strip().splitlines()
            probe['version'] = version_text[0] if version_text else ''
            probe['available'] = result.returncode == 0
        except Exception as e:
            probe['version'] = f'probe_failed:{type(e).__name__}'
            probe['available'] = False

        self._slither_probe_cache = probe
        return probe
    
    def _create_execution_plan(
        self,
        address: str,
        contract_type: str,
        has_source: bool,
        enable_ai: bool,
        enable_poa: bool,
        capability_coverage: Dict[str, bool],
        degraded_flags: List[str]
    ) -> ExecutionPlan:
        """
        创建执行计划
        
        Args:
            address: 合约地址
            contract_type: 合约类型
            has_source: 是否有源码
            enable_ai: 是否启用 AI
            enable_poa: 是否生成 PoA
        
        Returns:
            ExecutionPlan
        """
        # 基础智能体（必需）
        agents = ['StaticAgent']
        
        # 字节码智能体（无源码时必需）
        if not has_source:
            agents.append('BytecodeAgent')
        
        # 有源码时仍以 StaticAgent 为主，后续再接入 SymbolicAgent
        if has_source and 'StaticAgent' not in agents:
            agents.append('StaticAgent')
        
        # AI 智能体（可选）
        if enable_ai:
            agents.append('AIAgent')
        
        # DApp 专项智能体（特定类型）
        if contract_type in ['lending', 'dex', 'staking', 'bridge']:
            agents.append('DAppAgent')
        
        # PoA 智能体（可选）
        if enable_poa:
            agents.append('PoAAgent')
        
        # 并行分组策略
        parallel_groups = self._create_parallel_groups(
            agents,
            contract_type,
            has_source
        )
        
        # 估算耗时
        estimated_duration = self._estimate_duration(
            agents,
            contract_type,
            has_source
        )
        
        # 优先级
        priority_level = self._determine_priority(contract_type)
        
        return ExecutionPlan(
            contract_address=address,
            contract_type=contract_type,
            has_source=has_source,
            agents=agents,
            parallel_groups=parallel_groups,
            estimated_duration=estimated_duration,
            priority_level=priority_level,
            capability_coverage=capability_coverage,
            degraded_flags=degraded_flags
        )
    
    def _create_parallel_groups(
        self,
        agents: List[str],
        contract_type: str,
        has_source: bool
    ) -> List[List[str]]:
        """
        创建并行执行分组
        
        策略:
        - 批次 1: 快速分析（Static, Bytecode）
        - 批次 2: 深度分析（Symbolic, AI, DApp）
        - 批次 3: 攻击验证（PoA）
        """
        groups = []
        
        # 批次 1: 快速分析
        batch1 = []
        if 'StaticAgent' in agents:
            batch1.append('StaticAgent')
        if 'BytecodeAgent' in agents:
            batch1.append('BytecodeAgent')
        if batch1:
            groups.append(batch1)
        
        # 批次 2: 深度分析
        batch2 = []
        if 'AIAgent' in agents:
            batch2.append('AIAgent')
        if 'DAppAgent' in agents:
            batch2.append('DAppAgent')
        if batch2:
            groups.append(batch2)
        
        # 批次 3: 攻击验证
        if 'PoAAgent' in agents:
            groups.append(['PoAAgent'])
        
        return groups
    
    def _estimate_duration(
        self,
        agents: List[str],
        contract_type: str,
        has_source: bool
    ) -> float:
        """
        估算总耗时
        
        基于历史数据的经验值
        """
        duration_map = {
            'StaticAgent': 5.0,
            'BytecodeAgent': 10.0,
            'SymbolicAgent': 30.0,
            'AIAgent': 15.0,
            'DAppAgent': 10.0,
            'PoAAgent': 20.0
        }
        
        # 并行执行，取每批次最大值
        total = 0
        for agent in agents:
            total += duration_map.get(agent, 10.0)
        
        # 并行优化（假设 3 批次）
        return total / 2.5
    
    def _determine_priority(self, contract_type: str) -> str:
        """
        确定优先级
        
        高风险类型优先处理
        """
        high_priority_types = ['lending', 'bridge', 'dex']
        
        if contract_type in high_priority_types:
            return 'HIGH'
        elif contract_type == 'staking':
            return 'MEDIUM'
        else:
            return 'LOW'


# 使用示例
if __name__ == "__main__":
    import asyncio
    
    async def main():
        agent = PlanningAgent()
        
        context = {
            'address': '0x10ED43C718714eb63d5aA57B78B54704E256024E',
            'network': 'bsc_mainnet',
            'enable_ai': True,
            'enable_poa': False
        }
        
        result = await agent.execute(context)
        
        if result.status == AgentStatus.COMPLETED:
            plan: ExecutionPlan = result.metadata['execution_plan']
            print(f"合约类型: {plan.contract_type}")
            print(f"智能体: {plan.agents}")
            print(f"并行分组: {plan.parallel_groups}")
            print(f"预计耗时: {plan.estimated_duration:.1f}s")
    
    asyncio.run(main())
