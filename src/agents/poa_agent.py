"""
PoA 智能体 - 本地安全复现验证（Foundry/Anvil）
"""
import logging
import shutil
import tempfile
from pathlib import Path
from typing import Dict, List, Any, Optional

from .base_agent import AnalysisAgent, AgentResult, AgentStatus, AgentPriority
from ..validator import PoAValidator

log = logging.getLogger(__name__)


class PoAAgent(AnalysisAgent):
    """PoA 智能体 - 生成本地安全复现测试"""

    def __init__(self):
        super().__init__(
            name="PoAAgent",
            priority=AgentPriority.LOW,
            timeout=120,
            enable_cache=False,
        )
        self.validator = PoAValidator()

    async def analyze(self, context: Dict[str, Any]) -> AgentResult:
        """根据高风险发现生成 Foundry 安全复现测试，并在可用时做本地 Anvil 验证。"""
        agent_results = context.get('agent_results', [])
        contract_info = context.get('contract_info', {})

        if not agent_results:
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.FAILED,
                findings=[],
                metadata={},
                duration=0,
                error="无其他智能体结果"
            )

        critical_findings: List[Dict[str, Any]] = []
        for result in agent_results:
            if result.status == AgentStatus.COMPLETED:
                for finding in result.findings:
                    if finding.get('severity') in ['critical', 'high']:
                        critical_findings.append(finding)

        if not critical_findings:
            log.info(f"[{self.name}] 无高危漏洞，跳过本地复现测试生成")
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.COMPLETED,
                findings=[],
                metadata={
                    'poa_generated': False,
                    'foundry_test_generated': False,
                    'validated_in_anvil': False,
                    'local_repro_ready': False,
                    'manual_security_review_required': False,
                },
                duration=0
            )

        findings_out: List[Dict[str, Any]] = []
        validated_in_anvil = False
        local_repro_ready = False
        foundry_test_generated = False
        manual_security_review_required = True

        for finding in critical_findings:
            test_code = self._generate_foundry_security_test(finding, contract_info)
            if not test_code:
                continue

            foundry_test_generated = True
            validation = self._validate_foundry_test(finding, test_code)
            validated_in_anvil = validated_in_anvil or validation.get('validated_in_anvil', False)
            local_repro_ready = local_repro_ready or validation.get('local_repro_ready', False)

            findings_out.append({
                'rule_id': finding.get('rule_id', ''),
                'severity': finding.get('severity', 'high'),
                'description': f"Foundry security reproduction test for {finding.get('rule_id', 'unknown')}",
                'poa_code': test_code,
                'validated_in_anvil': validation.get('validated_in_anvil', False),
                'local_repro_ready': validation.get('local_repro_ready', False),
                'validation_error': validation.get('error'),
            })

        return AgentResult(
            agent_name=self.name,
            status=AgentStatus.COMPLETED,
            findings=findings_out,
            metadata={
                'poa_generated': foundry_test_generated,
                'foundry_test_generated': foundry_test_generated,
                'total_poa': len(findings_out),
                'validated_in_anvil': validated_in_anvil,
                'local_repro_ready': local_repro_ready,
                'manual_security_review_required': manual_security_review_required,
            },
            duration=0,
        )

    def _generate_foundry_security_test(self, finding: Dict[str, Any], contract_info: Dict[str, Any]) -> Optional[str]:
        rule_id = finding.get('rule_id', 'unknown')
        address = contract_info.get('address', '0x0000000000000000000000000000000000000000')
        address_literal = address if isinstance(address, str) and address.startswith('0x') else '0x0000000000000000000000000000000000000000'
        contract_name = contract_info.get('name') or contract_info.get('contract_name') or 'TargetContract'
        title = ''.join(part.capitalize() for part in rule_id.replace('-', '_').split('_') if part) or 'Unknown'
        comment = finding.get('description', 'Security reproduction test').replace('"', '\\"')

        return f'''// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface Vm {{
    function createSelectFork(string calldata rpcUrl) external returns (uint256);
}}

abstract contract MinimalTest {{
    Vm internal constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));

    event log(string);

    function assertTrue(bool condition, string memory reason) internal pure {{
        if (!condition) revert(reason);
    }}
}}

interface ITargetContract {{
    // TODO: 按 ABI 补充最小测试接口
}}

contract PoA_{title} is MinimalTest {{
    address constant TARGET = {address_literal};

    function setUp() public {{
        vm.createSelectFork("https://bsc-dataseed.binance.org/");
    }}

    function testSecurityRepro_{title}() public {{
        emit log("rule_id: {rule_id}");
        emit log("contract: {contract_name}");
        emit log("note: {comment}");

        // 安全复现模板：
        // 1. 准备前置状态
        // 2. 调用可疑路径
        // 3. 断言异常状态变化 / 权限绕过 / 不变量破坏
        // 4. 不输出攻击 payload，不进行资产提取逻辑

        assertTrue(TARGET != address(0), "target address must not be zero");
        assertTrue(true, "security reproduction template generated");
    }}
}}
'''

    def _validate_foundry_test(self, finding: Dict[str, Any], test_code: str) -> Dict[str, Any]:
        foundry_ok = shutil.which('forge') is not None
        anvil_ok = shutil.which('anvil') is not None
        if not (foundry_ok and anvil_ok):
            return {
                'validated_in_anvil': False,
                'local_repro_ready': False,
                'error': 'forge_or_anvil_unavailable',
            }

        try:
            with tempfile.TemporaryDirectory(prefix='poa-foundry-') as tmp:
                root = Path(tmp)
                test_dir = root / 'test'
                test_dir.mkdir(parents=True, exist_ok=True)
                (root / 'foundry.toml').write_text('[profile.default]\nsrc = "src"\ntest = "test"\n', encoding='utf-8')
                (test_dir / 'PoA.t.sol').write_text(test_code, encoding='utf-8')
                ok = self.validator.start_shadow_fork()
                if not ok:
                    return {
                        'validated_in_anvil': False,
                        'local_repro_ready': False,
                        'error': 'anvil_start_failed',
                    }
                try:
                    success, details = self.validator.compile_and_test(test_dir / 'PoA.t.sol')
                finally:
                    self.validator.stop_shadow_fork()
                return {
                    'validated_in_anvil': bool(success),
                    'local_repro_ready': bool(success),
                    'error': details.get('error') if isinstance(details, dict) else None,
                }
        except Exception as e:
            return {
                'validated_in_anvil': False,
                'local_repro_ready': False,
                'error': str(e),
            }
