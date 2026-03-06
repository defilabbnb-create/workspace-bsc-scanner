"""PoA 生成专家 - 自动生成可执行的漏洞利用脚本"""
import logging
import json
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

log = logging.getLogger(__name__)


class PoAGenerator:
    """PoA (Proof of Attack) 生成器 - 利用 122B 深度推理生成攻击脚本"""
    
    def __init__(self, model_client=None):
        self.model_client = model_client
        self.exploits_dir = Path("data/exploits")
        self.exploits_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_poa(self, vulnerability: Dict, contract_address: str, bytecode: str = "") -> Optional[Dict]:
        """生成 PoA 攻击脚本"""
        if not self.model_client:
            log.error("122B 客户端未初始化")
            return None
        
        log.info(f"🎯 开始生成 PoA: {vulnerability.get('type', 'unknown')}")
        
        # 构建 PoA 生成提示词
        prompt = self._build_poa_prompt(vulnerability, contract_address, bytecode)
        
        try:
            # 调用 122B 深度推理（利用 400GB KV Cache）
            response = self.model_client.chat(
                prompt,
                max_tokens=4000,
                temperature=0.3,
                # 启用长上下文推理
                context_length=8000,
            )
            
            # 提取 Solidity 代码
            poa_code = self._extract_solidity_code(response)
            
            if not poa_code:
                log.error("未能提取有效的 Solidity 代码")
                return None
            
            # 保存 PoA 脚本
            file_path = self._save_poa(contract_address, poa_code, vulnerability)
            
            log.info(f"✅ PoA 已生成: {file_path}")
            
            return {
                'success': True,
                'file_path': str(file_path),
                'code': poa_code,
                'vulnerability': vulnerability,
                'contract_address': contract_address,
            }
            
        except Exception as e:
            log.error(f"PoA 生成失败: {e}")
            return {'success': False, 'error': str(e)}
    
    def _build_poa_prompt(self, vulnerability: Dict, contract_address: str, bytecode: str) -> str:
        """构建 PoA 生成提示词"""
        vuln_type = vulnerability.get('type', 'unknown')
        severity = vulnerability.get('severity', 'unknown')
        description = vulnerability.get('description', '')
        location = vulnerability.get('location', 'Unknown')
        
        # 根据漏洞类型选择攻击模板
        attack_template = self._get_attack_template(vuln_type)
        
        prompt = f"""你是智能合约安全专家和白帽黑客。请为以下高危漏洞生成一个完整的 PoA (Proof of Attack) 测试脚本。

## 漏洞信息
- 合约地址: {contract_address}
- 漏洞类型: {vuln_type}
- 严重程度: {severity.upper()}
- 代码位置: {location}
- 漏洞描述: {description}

## PoA 要求

### 1. 环境配置
- 使用 Foundry (forge test)
- Fork BSC 主网: `vm.createSelectFork("https://bsc-dataseed.binance.org/")`
- 区块高度: 最新区块

### 2. 攻击者设置
- 创建攻击者地址: `address attacker = address(0xDEAD)`
- 初始资金: `vm.deal(attacker, 100 ether)`
- 使用 `vm.prank(attacker)` 模拟攻击者

### 3. 攻击步骤
{attack_template}

### 4. 验证结果
- 使用 `assertGt()` 验证攻击成功
- 计算利润: `profit = attackerBalanceAfter - attackerBalanceBefore`
- 输出攻击结果

## 输出格式

生成完整的 Solidity 测试文件，包含：

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import "forge-std/Test.sol";
import "forge-std/console.sol";

interface IVulnerableContract {{
    // 根据漏洞类型定义接口
}}

contract Exploit_{vuln_type} is Test {{
    address constant TARGET = {contract_address};
    address attacker;
    
    function setUp() public {{
        // Fork BSC 主网
        vm.createSelectFork("https://bsc-dataseed.binance.org/");
        
        // 设置攻击者
        attacker = address(0xDEAD);
        vm.deal(attacker, 100 ether);
        
        console.log("=== PoA Setup ===");
        console.log("Target:", TARGET);
        console.log("Attacker:", attacker);
        console.log("Block:", block.number);
    }}
    
    function testExploit() public {{
        vm.startPrank(attacker);
        
        uint256 balanceBefore = attacker.balance;
        console.log("Balance Before:", balanceBefore);
        
        // === 攻击步骤 ===
        // TODO: 实现具体攻击逻辑
        
        uint256 balanceAfter = attacker.balance;
        console.log("Balance After:", balanceAfter);
        
        uint256 profit = balanceAfter - balanceBefore;
        console.log("Profit:", profit);
        
        // 验证攻击成功
        assertGt(profit, 0, "Attack failed: no profit");
        
        vm.stopPrank();
    }}
}}
```

## 关键要求
1. 代码必须可以直接运行: `forge test --match-contract Exploit_{vuln_type} -vvv`
2. 包含详细的 console.log 输出
3. 攻击步骤必须具体可执行
4. 使用真实的 BSC 主网数据
5. 如果需要闪电贷，使用 PancakeSwap V2 Router
6. 所有地址使用 checksum 格式

请生成完整的 PoA 代码。
"""
        
        return prompt
    
    def _get_attack_template(self, vuln_type: str) -> str:
        """获取攻击模板"""
        templates = {
            'access_control_bypass': """
步骤 1: 直接调用受保护的函数（绕过权限检查）
步骤 2: 执行敏感操作（mint, withdraw, upgrade）
步骤 3: 验证攻击成功（余额增加或权限获取）
""",
            'reentrancy': """
步骤 1: 部署攻击合约（包含 fallback/receive 函数）
步骤 2: 调用目标合约的提现函数
步骤 3: 在 fallback 中重入调用提现函数
步骤 4: 重复步骤 3 直到目标合约余额耗尽
""",
            'integer_overflow': """
步骤 1: 构造溢出输入（uint256.max + 1）
步骤 2: 调用存在溢出漏洞的函数
步骤 3: 验证余额异常增加
""",
            'price_manipulation': """
步骤 1: 从 PancakeSwap 获取闪电贷
步骤 2: 操纵价格喂价（通过大额交易）
步骤 3: 利用错误价格执行套利
步骤 4: 归还闪电贷并获利
""",
            'logic_bypass': """
步骤 1: 分析业务逻辑漏洞
步骤 2: 构造特殊输入绕过检查
步骤 3: 执行非预期操作
步骤 4: 验证攻击成功
""",
            'signature_forgery': """
步骤 1: 构造伪造的签名（ecrecover 返回零地址）
步骤 2: 调用需要签名验证的函数
步骤 3: 绕过签名检查
步骤 4: 执行敏感操作
""",
        }
        
        return templates.get(vuln_type, """
步骤 1: 分析漏洞成因
步骤 2: 构造攻击输入
步骤 3: 执行攻击
步骤 4: 验证结果
""")
    
    def _extract_solidity_code(self, response: str) -> Optional[str]:
        """从响应中提取 Solidity 代码"""
        # 查找 Solidity 代码块
        if '```solidity' in response:
            start = response.find('```solidity') + 11
            end = response.find('```', start)
            return response[start:end].strip()
        elif '```' in response:
            start = response.find('```') + 3
            end = response.find('```', start)
            code = response[start:end].strip()
            # 验证是否为 Solidity 代码
            if 'pragma solidity' in code or 'contract' in code:
                return code
        
        # 尝试直接提取（如果没有代码块标记）
        if 'pragma solidity' in response:
            return response.strip()
        
        return None
    
    def _save_poa(self, contract_address: str, code: str, vulnerability: Dict) -> Path:
        """保存 PoA 脚本"""
        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        vuln_type = vulnerability.get('type', 'unknown').replace('_', '-')
        filename = f"{contract_address}_{vuln_type}_{timestamp}.test.sol"
        
        file_path = self.exploits_dir / filename
        
        # 添加元数据注释
        metadata = f"""// PoA Generated by 122B
// Contract: {contract_address}
// Vulnerability: {vulnerability.get('type', 'unknown')}
// Severity: {vulnerability.get('severity', 'unknown').upper()}
// Generated: {datetime.now().isoformat()}
// Description: {vulnerability.get('description', 'N/A')}

"""
        
        full_code = metadata + code
        
        # 保存文件
        file_path.write_text(full_code, encoding='utf-8')
        
        # 同时保存 JSON 元数据
        meta_path = file_path.with_suffix('.json')
        meta_data = {
            'contract_address': contract_address,
            'vulnerability': vulnerability,
            'generated_at': datetime.now().isoformat(),
            'file_path': str(file_path),
        }
        meta_path.write_text(json.dumps(meta_data, indent=2, ensure_ascii=False), encoding='utf-8')
        
        return file_path
    
    def generate_batch_poa(self, vulnerabilities: List[Dict], contract_address: str) -> List[Dict]:
        """批量生成 PoA"""
        results = []
        
        for vuln in vulnerabilities:
            # 只为高危漏洞生成 PoA
            if vuln.get('severity') in ['critical', 'high']:
                result = self.generate_poa(vuln, contract_address)
                if result:
                    results.append(result)
        
        return results
    
    def list_exploits(self) -> List[Dict]:
        """列出所有已生成的 PoA"""
        exploits = []
        
        for sol_file in self.exploits_dir.glob("*.test.sol"):
            meta_file = sol_file.with_suffix('.json')
            
            if meta_file.exists():
                try:
                    meta_data = json.loads(meta_file.read_text(encoding='utf-8'))
                    exploits.append({
                        'file': str(sol_file),
                        'meta': meta_data,
                    })
                except Exception as e:
                    log.warning(f"读取元数据失败: {e}")
        
        return exploits


class PoAIntegration:
    """PoA 集成 - 自动触发 PoA 生成"""
    
    def __init__(self, poa_generator: PoAGenerator):
        self.poa_generator = poa_generator
    
    def auto_generate_on_scan(self, scan_result: Dict) -> Optional[List[Dict]]:
        """扫描完成后自动生成 PoA"""
        vulnerabilities = scan_result.get('analysis', {}).get('vulnerabilities', [])
        contract_address = scan_result.get('address', '')
        
        if not vulnerabilities:
            return None
        
        # 过滤高危漏洞
        high_risk_vulns = [
            v for v in vulnerabilities
            if v.get('severity') in ['critical', 'high']
        ]
        
        if not high_risk_vulns:
            log.info("未发现高危漏洞，跳过 PoA 生成")
            return None
        
        log.info(f"🎯 发现 {len(high_risk_vulns)} 个高危漏洞，开始生成 PoA...")
        
        # 批量生成 PoA
        results = self.poa_generator.generate_batch_poa(high_risk_vulns, contract_address)
        
        if results:
            log.info(f"✅ 成功生成 {len(results)} 个 PoA 脚本")
        
        return results


def main():
    """测试 PoA 生成器"""
    import argparse
    
    parser = argparse.ArgumentParser(description="PoA 生成器")
    parser.add_argument("--address", required=True, help="合约地址")
    parser.add_argument("--type", required=True, help="漏洞类型")
    parser.add_argument("--severity", default="critical", help="严重程度")
    parser.add_argument("--description", default="", help="漏洞描述")
    parser.add_argument("--list", action="store_true", help="列出所有 PoA")
    
    args = parser.parse_args()
    
    logging.basicConfig(level=logging.INFO)
    
    # 初始化生成器
    from src.unified_client import UnifiedModelClient
    model_client = UnifiedModelClient()
    generator = PoAGenerator(model_client=model_client)
    
    if args.list:
        # 列出所有 PoA
        exploits = generator.list_exploits()
        print(f"\n找到 {len(exploits)} 个 PoA 脚本:")
        for exploit in exploits:
            print(f"  - {exploit['file']}")
            print(f"    合约: {exploit['meta'].get('contract_address', 'Unknown')}")
            print(f"    漏洞: {exploit['meta'].get('vulnerability', {}).get('type', 'Unknown')}")
    else:
        # 生成 PoA
        vulnerability = {
            'type': args.type,
            'severity': args.severity,
            'description': args.description,
            'location': 'Unknown',
        }
        
        result = generator.generate_poa(vulnerability, args.address)
        
        if result and result.get('success'):
            print(f"\n✅ PoA 已生成: {result['file_path']}")
            print(f"\n运行测试:")
            print(f"  cd data/exploits")
            print(f"  forge test --match-contract Exploit_{args.type} -vvv")
        else:
            print(f"\n❌ PoA 生成失败: {result.get('error', 'Unknown')}")


if __name__ == "__main__":
    main()
