"""自动化审计报告生成器 - PDF + PoC + 修复建议"""
import logging
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger(__name__)


class AuditReportGenerator:
    """自动化审计报告生成器"""
    
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        # 延迟导入，避免循环依赖
        self.client = None
    
    def generate_report(self, scan_result: dict) -> str:
        """生成完整审计报告"""
        address = scan_result.get('address', 'unknown')
        findings = scan_result.get('findings', [])
        
        if not findings:
            return None
        
        log.info(f"📝 生成审计报告: {address}")
        
        # 1. 生成报告内容
        report_content = self._generate_content(scan_result)
        
        # 2. 保存 Markdown 报告
        report_path = self._save_markdown(address, report_content)
        
        # 3. 生成 PDF（可选）
        # pdf_path = self._convert_to_pdf(report_path)
        
        log.info(f"✅ 报告已生成: {report_path}")
        return str(report_path)
    
    def _generate_content(self, scan_result: dict) -> str:
        """使用 122B 生成报告内容"""
        address = scan_result.get('address', 'unknown')
        contract_name = scan_result.get('name', 'Unknown Contract')
        findings = scan_result.get('findings', [])
        risk_score = scan_result.get('risk_score', 0)
        risk_level = scan_result.get('risk_level', 'UNKNOWN')
        
        # 延迟初始化客户端
        if self.client is None:
            try:
                from .unified_client import UnifiedClient
                self.client = UnifiedClient(
                    base_url="http://localhost:1234",
                    model="qwen3.5-122b-finetuned"
                )
            except Exception as e:
                log.warning(f"无法初始化 AI 客户端: {e}")
                return self._generate_fallback_report(scan_result)
        
        # 构建提示词
        prompt = f"""你是智能合约安全审计专家。请为以下合约生成详细的安全审计报告。

合约信息：
- 地址: {address}
- 名称: {contract_name}
- 风险评分: {risk_score}/100
- 风险等级: {risk_level}

发现的漏洞：
"""
        
        for i, finding in enumerate(findings, 1):
            prompt += f"\n{i}. [{finding.get('severity', 'unknown').upper()}] {finding.get('description', '')}"
            if finding.get('line'):
                prompt += f"\n   代码行: {finding.get('line')}"
            if finding.get('code'):
                prompt += f"\n   代码: {finding.get('code')}"
        
        prompt += """

请生成包含以下部分的审计报告：

1. 执行摘要
2. 漏洞详情（每个漏洞包含）：
   - 漏洞描述
   - 严重程度
   - 攻击场景（PoC 伪代码）
   - 修复建议（Secure Code）
3. 总体风险评估
4. 修复优先级

要求：
- 专业、简洁
- PoC 使用 Solidity 伪代码
- 修复代码要完整可用
- 按严重程度排序
"""
        
        try:
            response = self.client.chat(prompt, max_tokens=3000, temperature=0.3)
            return response
        except Exception as e:
            log.error(f"生成报告内容失败: {e}")
            return self._generate_fallback_report(scan_result)
    
    def _generate_fallback_report(self, scan_result: dict) -> str:
        """生成备用报告（不依赖模型）"""
        address = scan_result.get('address', 'unknown')
        contract_name = scan_result.get('name', 'Unknown Contract')
        findings = scan_result.get('findings', [])
        risk_score = scan_result.get('risk_score', 0)
        risk_level = scan_result.get('risk_level', 'UNKNOWN')
        
        report = f"""# 智能合约安全审计报告

## 合约信息
- **地址**: `{address}`
- **名称**: {contract_name}
- **风险评分**: {risk_score}/100
- **风险等级**: {risk_level}
- **审计时间**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}

---

## 执行摘要

本次审计发现 **{len(findings)}** 个安全问题，其中：
"""
        
        severity_counts = {}
        for f in findings:
            sev = f.get('severity', 'unknown')
            severity_counts[sev] = severity_counts.get(sev, 0) + 1
        
        for sev, count in sorted(severity_counts.items(), key=lambda x: ['critical', 'high', 'medium', 'low'].index(x[0]) if x[0] in ['critical', 'high', 'medium', 'low'] else 999):
            report += f"- **{sev.upper()}**: {count} 个\n"
        
        report += "\n---\n\n## 漏洞详情\n\n"
        
        for i, finding in enumerate(findings, 1):
            severity = finding.get('severity', 'unknown').upper()
            desc = finding.get('description', '未知漏洞')
            rule_id = finding.get('rule_id', 'unknown')
            line = finding.get('line', 'N/A')
            code = finding.get('code', '')
            
            report += f"### {i}. [{severity}] {desc}\n\n"
            report += f"**规则ID**: `{rule_id}`\n\n"
            
            if line != 'N/A':
                report += f"**代码行**: {line}\n\n"
            
            if code:
                report += f"**代码片段**:\n```solidity\n{code}\n```\n\n"
            
            # 添加 PoC 和修复建议
            poc, fix = self._get_poc_and_fix(rule_id)
            
            if poc:
                report += f"**攻击场景 (PoC)**:\n```solidity\n{poc}\n```\n\n"
            
            if fix:
                report += f"**修复建议**:\n```solidity\n{fix}\n```\n\n"
            
            report += "---\n\n"
        
        report += f"""## 总体风险评估

- **风险等级**: {risk_level}
- **风险评分**: {risk_score}/100
- **建议**: {'立即修复所有高危漏洞' if risk_score >= 70 else '建议修复中高危漏洞'}

## 修复优先级

1. **Critical**: 立即修复（24小时内）
2. **High**: 高优先级（1周内）
3. **Medium**: 中优先级（1个月内）
4. **Low**: 低优先级（可选）

---

*本报告由 BSC Scanner 自动生成*
"""
        
        return report
    
    def _get_poc_and_fix(self, rule_id: str) -> tuple[str, str]:
        """获取 PoC 和修复建议"""
        templates = {
            'reentrancy_call_value': (
                """// 攻击合约
contract Attacker {
    function attack(address victim) external {
        victim.call{value: 1 ether}("");
        // 在回调中再次调用 withdraw
    }
    
    receive() external payable {
        // 重入攻击
        victim.withdraw(1 ether);
    }
}""",
                """// 修复：使用 Checks-Effects-Interactions 模式
function withdraw(uint amount) public {
    require(balances[msg.sender] >= amount);
    balances[msg.sender] -= amount;  // 先更新状态
    (bool success, ) = msg.sender.call{value: amount}("");
    require(success);
}

// 或使用 ReentrancyGuard
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";

function withdraw(uint amount) public nonReentrant {
    require(balances[msg.sender] >= amount);
    (bool success, ) = msg.sender.call{value: amount}("");
    require(success);
    balances[msg.sender] -= amount;
}"""
            ),
            'flashloan_no_reentrancy_guard': (
                """// 攻击场景
contract Attacker {
    function attack() external {
        // 借出闪电贷
        lendingPool.flashLoan(address(this), token, amount, data);
    }
    
    function executeOperation(...) external returns (bool) {
        // 重入攻击：再次调用 flashLoan
        lendingPool.flashLoan(address(this), token, amount2, data);
        return true;
    }
}""",
                """// 修复：添加重入保护
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";

function executeOperation(
    address[] calldata assets,
    uint256[] calldata amounts,
    uint256[] calldata premiums,
    address initiator,
    bytes calldata params
) external nonReentrant returns (bool) {
    // 闪电贷逻辑
    return true;
}"""
            ),
            'price_manipulation': (
                """// 攻击场景
contract Attacker {
    function attack() external {
        // 1. 闪电贷借出大量代币
        flashLoan(token, largeAmount);
        
        // 2. 操纵价格
        swap(token, largeAmount);
        
        // 3. 利用被操纵的价格
        victim.buyAtManipulatedPrice();
        
        // 4. 还原价格并还款
        swap(token, largeAmount);
        repayFlashLoan();
    }
}""",
                """// 修复：使用 TWAP 或预言机
import "@uniswap/v2-periphery/contracts/libraries/UniswapV2OracleLibrary.sol";

contract SecureContract {
    uint32 public constant PERIOD = 1 hours;
    
    function getPrice() public view returns (uint) {
        // 使用时间加权平均价格
        (uint price0Cumulative, uint price1Cumulative, uint32 blockTimestamp) = 
            UniswapV2OracleLibrary.currentCumulativePrices(pair);
        
        uint timeElapsed = blockTimestamp - blockTimestampLast;
        require(timeElapsed >= PERIOD, "Price not ready");
        
        return (price0Cumulative - price0CumulativeLast) / timeElapsed;
    }
}"""
            ),
            'unchecked_low_level_call': (
                """// 漏洞代码
function transfer(address to, uint amount) public {
    to.call(abi.encodeWithSignature("receive()", amount));
    // 未检查返回值，调用可能失败但不会回滚
}""",
                """// 修复：检查返回值
function transfer(address to, uint amount) public {
    (bool success, ) = to.call(abi.encodeWithSignature("receive()", amount));
    require(success, "Transfer failed");
}

// 或使用 Address.functionCall
import "@openzeppelin/contracts/utils/Address.sol";

function transfer(address to, uint amount) public {
    Address.functionCall(to, abi.encodeWithSignature("receive()", amount));
}"""
            ),
        }
        
        return templates.get(rule_id, (None, None))
    
    def _save_markdown(self, address: str, content: str) -> Path:
        """保存 Markdown 报告"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"audit_{address[:10]}_{timestamp}.md"
        filepath = self.output_dir / filename
        
        filepath.write_text(content, encoding='utf-8')
        return filepath
    
    def _convert_to_pdf(self, markdown_path: Path) -> Path:
        """转换 Markdown 为 PDF（需要 pandoc）"""
        try:
            import subprocess
            pdf_path = markdown_path.with_suffix('.pdf')
            
            subprocess.run([
                'pandoc',
                str(markdown_path),
                '-o', str(pdf_path),
                '--pdf-engine=xelatex',
                '-V', 'geometry:margin=1in',
            ], check=True)
            
            return pdf_path
        except Exception as e:
            log.warning(f"PDF 转换失败: {e}")
            return None
