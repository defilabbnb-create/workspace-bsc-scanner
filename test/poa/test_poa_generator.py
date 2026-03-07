#!/usr/bin/env python3
"""测试 PoA 生成器"""
import sys
sys.path.insert(0, '/Users/v188/workspace-bsc-scanner')

import logging
from src.poa_generator import PoAGenerator, PoAIntegration

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)


def test_poa_generator():
    """测试 PoA 生成器"""
    print("="*60)
    print("测试: PoA 生成器")
    print("="*60)
    
    # 初始化（不使用真实 122B，仅测试结构）
    generator = PoAGenerator(model_client=None)
    
    print("\n1. 目录创建:")
    print(f"  Exploits 目录: {generator.exploits_dir}")
    print(f"  目录存在: {generator.exploits_dir.exists()}")
    
    print("\n2. 攻击模板:")
    templates = [
        'access_control_bypass',
        'reentrancy',
        'integer_overflow',
        'price_manipulation',
    ]
    
    for template in templates:
        attack_steps = generator._get_attack_template(template)
        print(f"\n  {template}:")
        print(f"    {attack_steps.strip()[:100]}...")
    
    print("\n3. PoA 提示词构建:")
    test_vuln = {
        'type': 'access_control_bypass',
        'severity': 'critical',
        'description': 'mint 函数缺少权限检查',
        'location': 'Line 45',
    }
    
    prompt = generator._build_poa_prompt(
        test_vuln,
        "0x1234567890abcdef1234567890abcdef12345678",
        ""
    )
    
    print(f"  提示词长度: {len(prompt)} 字符")
    print(f"  包含 Fork BSC: {'vm.createSelectFork' in prompt}")
    print(f"  包含攻击者设置: {'address attacker' in prompt}")
    print(f"  包含验证步骤: {'assertGt' in prompt}")
    
    print("\n4. Solidity 代码提取:")
    test_response = """
这是一个测试响应。

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract TestExploit {
    function attack() public {
        // Attack logic
    }
}
```

测试完成。
"""
    
    extracted = generator._extract_solidity_code(test_response)
    print(f"  提取成功: {extracted is not None}")
    if extracted:
        print(f"  代码长度: {len(extracted)} 字符")
        print(f"  包含 pragma: {'pragma solidity' in extracted}")
    
    print("\n✅ PoA 生成器测试完成")


def test_poa_integration():
    """测试 PoA 集成"""
    print("\n" + "="*60)
    print("测试: PoA 集成")
    print("="*60)
    
    generator = PoAGenerator(model_client=None)
    integration = PoAIntegration(generator)
    
    # 模拟扫描结果
    mock_scan_result = {
        'address': '0x1234567890abcdef1234567890abcdef12345678',
        'analysis': {
            'vulnerabilities': [
                {
                    'type': 'access_control_bypass',
                    'severity': 'critical',
                    'description': 'mint 函数缺少权限检查',
                    'location': 'Line 45',
                },
                {
                    'type': 'reentrancy',
                    'severity': 'high',
                    'description': '外部调用后状态更新',
                    'location': 'Line 78',
                },
                {
                    'type': 'info_leak',
                    'severity': 'low',
                    'description': '信息泄露',
                    'location': 'Line 102',
                },
            ],
        },
    }
    
    print("\n1. 漏洞过滤:")
    vulnerabilities = mock_scan_result['analysis']['vulnerabilities']
    high_risk = [v for v in vulnerabilities if v['severity'] in ['critical', 'high']]
    print(f"  总漏洞数: {len(vulnerabilities)}")
    print(f"  高危漏洞: {len(high_risk)}")
    
    print("\n2. 自动触发逻辑:")
    print(f"  集成器初始化: {integration is not None}")
    print(f"  PoA 生成器: {integration.poa_generator is not None}")
    
    print("\n✅ PoA 集成测试完成")


def test_exploit_listing():
    """测试 PoA 列表"""
    print("\n" + "="*60)
    print("测试: PoA 列表")
    print("="*60)
    
    generator = PoAGenerator(model_client=None)
    
    exploits = generator.list_exploits()
    print(f"\n  已生成的 PoA: {len(exploits)}")
    
    if exploits:
        for exploit in exploits[:3]:
            print(f"\n  文件: {exploit['file']}")
            meta = exploit.get('meta', {})
            print(f"    合约: {meta.get('contract_address', 'Unknown')}")
            print(f"    漏洞: {meta.get('vulnerability', {}).get('type', 'Unknown')}")
    else:
        print("  （暂无 PoA 脚本）")
    
    print("\n✅ PoA 列表测试完成")


def main():
    print("\n" + "="*60)
    print("🚀 PoA 生成器测试套件")
    print("="*60)
    
    try:
        # 测试 1: PoA 生成器
        test_poa_generator()
        
        # 测试 2: PoA 集成
        test_poa_integration()
        
        # 测试 3: PoA 列表
        test_exploit_listing()
        
        print("\n" + "="*60)
        print("✅ 所有测试通过")
        print("="*60)
        
        print("\n下一步:")
        print("1. 生成真实 PoA:")
        print("   python3 -m src.poa_generator --address 0x... --type access_control_bypass")
        print("2. 列出所有 PoA:")
        print("   python3 -m src.poa_generator --list")
        print("3. 运行 PoA 测试:")
        print("   cd data/exploits && forge test -vvv")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
