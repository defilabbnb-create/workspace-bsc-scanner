#!/usr/bin/env python3
"""测试增强版 DApp 分析器"""
import sys
sys.path.insert(0, '/Users/v188/workspace-bsc-scanner')

import logging
from src.dapp_analyzer import DecompilerEngine, EnhancedDAppAnalyzer
from src.dapp_classifier import DAppClassifier
from src.unified_client import UnifiedModelClient

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)


def test_decompiler_engine():
    """测试反编译引擎"""
    print("="*60)
    print("测试 1: 反编译引擎")
    print("="*60)
    
    # 初始化
    model_client = UnifiedModelClient()
    decompiler = DecompilerEngine(model_client=model_client)
    
    # 测试字节码（简化版）
    test_bytecode = "0x6080604052348015600f57600080fd5b506004361060285760003560e01c8063"
    
    print("\n1. 知识库加载:")
    print(f"  漏洞模式: {len(decompiler.knowledge_base.get('patterns', []))}")
    print(f"  案例研究: {len(decompiler.knowledge_base.get('case_studies', []))}")
    
    print("\n2. 反编译测试:")
    print(f"  字节码长度: {len(test_bytecode)}")
    
    # 注意：实际反编译需要完整字节码和安装 Panoramix/Heimdall
    print("  ⚠️  需要完整字节码和反编译器")
    
    print("\n3. 关键函数提取:")
    test_pseudocode = """
LABEL_0x10:
    CALLER
    PUSH 0x00
    SLOAD
    EQ
    JUMPI LABEL_0x20
    REVERT
LABEL_0x20:
    CALLVALUE
    DELEGATECALL
    SELFDESTRUCT
"""
    
    critical_funcs = decompiler.extract_critical_functions(test_pseudocode)
    print(f"  检测到 {len(critical_funcs)} 个关键函数")
    for func in critical_funcs:
        print(f"    - {func['pattern']} (行 {func['line']}, 严重度: {func['severity']})")
    
    print("\n4. 逻辑重组:")
    reconstructed = decompiler.reconstruct_logic(test_pseudocode)
    print(f"  原始长度: {len(test_pseudocode)}")
    print(f"  重组后长度: {len(reconstructed)}")
    print(f"  示例:\n{reconstructed[:200]}")
    
    print("\n✅ 反编译引擎测试完成")


def test_semantic_analysis():
    """测试深度语义分析"""
    print("\n" + "="*60)
    print("测试 2: 深度语义分析（122B）")
    print("="*60)
    
    model_client = UnifiedModelClient()
    decompiler = DecompilerEngine(model_client=model_client)
    
    # 测试伪代码
    test_pseudocode = """
LABEL_withdraw:
    CALLER
    PUSH owner_address
    SLOAD
    EQ
    JUMPI LABEL_authorized
    REVERT
LABEL_authorized:
    CALLVALUE
    PUSH recipient
    CALL
    SELFDESTRUCT owner_address
"""
    
    print("\n调用 122B 进行语义分析...")
    print("（这将调用本地 122B 模型，可能需要 10-30 秒）")
    
    try:
        result = decompiler.deep_semantic_analysis(test_pseudocode, "0xTest")
        
        if result.get('success'):
            print("\n✅ 分析成功")
            analysis = result.get('analysis', {})
            
            print(f"\n核心函数: {len(analysis.get('core_functions', []))}")
            for func in analysis.get('core_functions', [])[:3]:
                print(f"  - {func.get('name', 'unknown')}: {func.get('description', '')}")
            
            print(f"\n漏洞: {len(analysis.get('vulnerabilities', []))}")
            for vuln in analysis.get('vulnerabilities', [])[:3]:
                print(f"  - {vuln.get('type', 'unknown')} ({vuln.get('severity', 'unknown')})")
                print(f"    位置: {vuln.get('location', 'Unknown')}")
        else:
            print(f"\n⚠️  分析失败: {result.get('error', 'Unknown')}")
            print(f"原始响应: {result.get('raw_response', '')[:200]}...")
    
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
    
    print("\n✅ 语义分析测试完成")


def test_enhanced_analyzer():
    """测试增强版分析器"""
    print("\n" + "="*60)
    print("测试 3: 增强版 DApp 分析器")
    print("="*60)
    
    # 初始化组件
    classifier = DAppClassifier()
    model_client = UnifiedModelClient()
    decompiler = DecompilerEngine(model_client=model_client)
    analyzer = EnhancedDAppAnalyzer(classifier, decompiler)
    
    # 测试数据
    test_address = "0x1234567890abcdef1234567890abcdef12345678"
    test_bytecode = "0x6080604052348015600f57600080fd5b50"
    
    print("\n1. 组件初始化:")
    print(f"  Classifier: {classifier is not None}")
    print(f"  Decompiler: {decompiler is not None}")
    print(f"  Analyzer: {analyzer is not None}")
    
    print("\n2. Dashboard 数据生成:")
    mock_result = {
        'address': test_address,
        'category': 'swap',
        'is_opensource': False,
        'analysis': {
            'vulnerabilities': [
                {
                    'type': 'access_control_bypass',
                    'severity': 'critical',
                    'location': 'Line 45',
                    'description': 'mint 函数缺少权限检查',
                    'impact': '攻击者可无限铸币',
                },
                {
                    'type': 'reentrancy',
                    'severity': 'high',
                    'location': 'Line 78',
                    'description': '外部调用后状态更新',
                    'impact': '可能导致重入攻击',
                },
            ],
            'core_functions': [
                {
                    'name': 'withdraw',
                    'type': '提现',
                    'permission': 'onlyOwner',
                    'risk_level': 'critical',
                    'code_location': 'LABEL_0x123',
                },
            ],
        },
    }
    
    dashboard_data = analyzer._generate_dashboard_data(mock_result)
    
    print(f"  总漏洞数: {dashboard_data['total_vulnerabilities']}")
    print(f"  极高风险: {dashboard_data['critical_count']}")
    print(f"  高风险: {dashboard_data['high_count']}")
    print(f"  核心函数: {len(dashboard_data['core_functions'])}")
    
    print("\n3. 漏洞分类展示:")
    for vuln in dashboard_data['vulnerabilities']:
        print(f"  [{vuln['severity'].upper()}] {vuln['type']}")
        print(f"    位置: {vuln['location']}")
        print(f"    影响: {vuln['impact']}")
    
    print("\n✅ 增强版分析器测试完成")


def main():
    print("\n" + "="*60)
    print("🚀 增强版 DApp 分析器测试套件")
    print("="*60)
    
    try:
        # 测试 1: 反编译引擎
        test_decompiler_engine()
        
        # 测试 2: 深度语义分析（可选，需要 122B）
        # test_semantic_analysis()
        
        # 测试 3: 增强版分析器
        test_enhanced_analyzer()
        
        print("\n" + "="*60)
        print("✅ 所有测试通过")
        print("="*60)
        
        print("\n下一步:")
        print("1. 安装反编译器:")
        print("   pip install panoramix-decompiler")
        print("   cargo install heimdall-rs")
        print("2. 运行完整分析:")
        print("   python3 -m src.async_analyzer")
        print("3. 查看 Dashboard:")
        print("   http://localhost:8502/")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
