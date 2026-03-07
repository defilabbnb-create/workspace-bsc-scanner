#!/usr/bin/env python3
"""测试 DApp 深度画像系统"""
import sys
sys.path.insert(0, '/Users/v188/workspace-bsc-scanner')

from src.dapp_classifier import DAppClassifier
from src.dapp_analyzer import DecompilerEngine, DAppAnalyzer


def test_classifier():
    """测试 DApp 分类器"""
    print("="*60)
    print("测试 1: DApp 分类器")
    print("="*60)
    
    classifier = DAppClassifier()
    
    # 测试用例
    test_cases = [
        {
            'name': 'Uniswap V2 Pair',
            'sigs': {
                '0x022c0d9f',  # swap
                '0x0902f1ac',  # getReserves
                '0x70a08231',  # balanceOf
            },
            'expected': 'swap'
        },
        {
            'name': 'Standard ERC20',
            'sigs': {
                '0x06fdde03',  # name
                '0x95d89b41',  # symbol
                '0x313ce567',  # decimals
                '0x18160ddd',  # totalSupply
                '0x70a08231',  # balanceOf
                '0xa9059cbb',  # transfer
                '0x23b872dd',  # transferFrom
                '0x095ea7b3',  # approve
            },
            'expected': 'token'
        },
        {
            'name': 'Staking Contract',
            'sigs': {
                '0xa694fc3a',  # stake
                '0x2e17de78',  # unstake
                '0x3d18b912',  # getReward
            },
            'expected': 'staking'
        },
    ]
    
    passed = 0
    for case in test_cases:
        # 模拟字节码（包含函数签名）
        bytecode = ''.join([sig[2:] for sig in case['sigs']])
        
        result = classifier.classify_dapp(case['sigs'])
        
        if result == case['expected']:
            print(f"✅ {case['name']}: {result}")
            passed += 1
        else:
            print(f"❌ {case['name']}: 期望 {case['expected']}, 得到 {result}")
    
    print(f"\n通过: {passed}/{len(test_cases)}")
    return passed == len(test_cases)


def test_decompiler():
    """测试反编译器"""
    print("\n" + "="*60)
    print("测试 2: 反编译器")
    print("="*60)
    
    decompiler = DecompilerEngine()
    
    # 测试字节码（简化版）
    test_bytecode = "6080604052348015600f57600080fd5b50"
    
    # 提取关键函数
    pseudocode = """
    function withdraw(uint256 amount) public {
        require(balances[msg.sender] >= amount);
        msg.sender.call{value: amount}("");  // CALL
        balances[msg.sender] -= amount;
    }
    
    function upgrade(address newImpl) public onlyOwner {
        implementation = newImpl;  // DELEGATECALL risk
    }
    """
    
    critical_funcs = decompiler.extract_critical_functions(pseudocode)
    
    print(f"提取到 {len(critical_funcs)} 个关键函数")
    for func in critical_funcs:
        print(f"  - 行 {func['line']}: {func['pattern']}")
    
    if len(critical_funcs) >= 2:
        print("✅ 关键函数提取成功")
        return True
    else:
        print("❌ 关键函数提取失败")
        return False


def test_dapp_analyzer():
    """测试 DApp 分析器"""
    print("\n" + "="*60)
    print("测试 3: DApp 分析器")
    print("="*60)
    
    classifier = DAppClassifier()
    decompiler = DecompilerEngine()
    analyzer = DAppAnalyzer(classifier, decompiler)
    
    # 测试开源合约
    source_code = """
    pragma solidity ^0.8.0;
    
    contract VulnerableSwap {
        function swap() public payable {
            (uint reserve0, uint reserve1) = pair.getReserves();
            uint price = reserve1 / reserve0;
            
            msg.sender.call{value: msg.value}("");
            balances[msg.sender] += msg.value;
        }
        
        function transferOwnership(address newOwner) public onlyOwner {
            owner = newOwner;
        }
    }
    """
    
    result = analyzer._analyze_opensource(source_code, "0x1234...")
    
    print(f"检测到 {len(result['checks'])} 个风险")
    for check in result['checks']:
        print(f"  - [{check['severity'].upper()}] {check['risk']}: {check['description']}")
    
    # 验证检测到的风险
    expected_risks = {'reentrancy', 'price_manipulation', 'ownership_transfer'}
    detected_risks = {check['risk'] for check in result['checks']}
    
    if expected_risks.issubset(detected_risks):
        print("✅ 开源合约分析成功")
        return True
    else:
        print(f"❌ 开源合约分析失败: 期望 {expected_risks}, 检测到 {detected_risks}")
        return False


def main():
    print("\n" + "="*60)
    print("🚀 DApp 深度画像系统测试")
    print("="*60)
    
    results = []
    results.append(("DApp 分类器", test_classifier()))
    results.append(("反编译器", test_decompiler()))
    results.append(("DApp 分析器", test_dapp_analyzer()))
    
    print("\n" + "="*60)
    print("📊 测试结果汇总")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{status} - {name}")
    
    print(f"\n总计: {passed}/{total} 通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！DApp 深度画像系统就绪。")
        print("\n下一步:")
        print("1. 集成到 monitor.py 实现自动过滤")
        print("2. 安装 Panoramix: pip install panoramix-decompiler")
        print("3. 测试真实 DApp 合约")
        return 0
    else:
        print(f"\n⚠️  {total - passed} 个测试失败。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
