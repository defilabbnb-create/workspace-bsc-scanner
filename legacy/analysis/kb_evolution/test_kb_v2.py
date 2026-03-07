"""
测试漏洞库 v2.0 优化
"""
import asyncio
import logging

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)


async def test_kb_v2():
    """测试知识库 v2.0"""
    from src.vulnerability_kb_v2 import (
        VulnerabilityKnowledgeBaseV2,
        initialize_kb_v2
    )
    
    log.info("=" * 60)
    log.info("🧪 测试漏洞库 v2.0")
    log.info("=" * 60)
    
    # 1. 初始化
    log.info("\n[1/4] 初始化知识库 v2.0...")
    kb = initialize_kb_v2()
    
    # 2. 查看统计
    log.info("\n[2/4] 知识库统计...")
    stats = kb.get_stats()
    
    log.info(f"  - 版本: {stats['version']}")
    log.info(f"  - 漏洞总数: {stats['total']}")
    log.info(f"  - 按严重性:")
    for severity, count in stats['by_severity'].items():
        log.info(f"    {severity}: {count}")
    log.info(f"  - 按分类:")
    for category, count in stats['by_category'].items():
        log.info(f"    {category}: {count}")
    
    # 3. 查询漏洞
    log.info("\n[3/4] 查询漏洞...")
    vuln = kb.get_vulnerability("REENTRANCY_001")
    
    if vuln:
        log.info(f"  ✅ 找到漏洞: {vuln.name}")
        log.info(f"    - 版本: {vuln.version}")
        log.info(f"    - 分类: {vuln.category}")
        log.info(f"    - 严重性: {vuln.severity.base} (CVSS: {vuln.severity.cvss_score})")
        log.info(f"    - 置信度: {vuln.confidence}")
        log.info(f"    - CWE: {vuln.cwe_id}")
        log.info(f"    - SWC: {vuln.swc_id}")
        log.info(f"    - 字节码特征: {vuln.bytecode_features.opcodes}")
        log.info(f"    - 案例研究: {len(vuln.case_studies)} 个")
    
    # 4. 搜索
    log.info("\n[4/4] 搜索测试...")
    
    critical_vulns = kb.search_by_severity("critical")
    log.info(f"  - Critical 漏洞: {len(critical_vulns)} 个")
    
    reentrancy_vulns = kb.search_by_category("reentrancy")
    log.info(f"  - Reentrancy 漏洞: {len(reentrancy_vulns)} 个")


async def test_feature_extraction():
    """测试特征提取"""
    from src.multi_level_features import MultiLevelFeatureExtractor
    
    log.info("\n" + "=" * 60)
    log.info("🧪 测试多层特征提取")
    log.info("=" * 60)
    
    extractor = MultiLevelFeatureExtractor()
    
    # 测试合约
    test_contract = {
        'bytecode': '60806040f1556080604055',  # 包含 CALL (f1) 和 SSTORE (55)
        'pseudocode': 'function withdraw() { call(); sstore(); }',
        'source_code': None
    }
    
    # 提取特征
    features = extractor.extract_all(test_contract)
    
    log.info("\n[L1] 字节码特征:")
    l1 = features['l1_bytecode']
    log.info(f"  - 字节码大小: {l1.get('bytecode_size', 0)} bytes")
    log.info(f"  - 控制流复杂度: {l1.get('control_flow_complexity', 0)}")
    log.info(f"  - 危险操作码: {l1.get('dangerous_opcodes', [])}")
    log.info(f"  - Opcode 序列数: {len(l1.get('opcode_sequences', []))}")
    
    log.info("\n[L2] 语义特征:")
    l2 = features['l2_semantic']
    log.info(f"  - 函数签名: {l2.get('function_signatures', [])}")
    log.info(f"  - 调用图: {l2.get('call_graph', [])}")
    log.info(f"  - 数据流: {l2.get('data_flow', [])}")
    log.info(f"  - 状态变量: {l2.get('state_variables', [])}")


async def test_smart_matcher():
    """测试智能匹配"""
    from src.vulnerability_kb_v2 import VulnerabilityKnowledgeBaseV2, initialize_kb_v2
    from src.smart_matcher_v2 import SmartMatcherV2
    
    log.info("\n" + "=" * 60)
    log.info("🧪 测试智能匹配引擎")
    log.info("=" * 60)
    
    # 初始化
    kb = initialize_kb_v2()
    matcher = SmartMatcherV2(kb)
    
    # 测试合约（包含重入特征）
    test_contract = {
        'address': '0xTEST',
        'bytecode': '60806040f1556080604055',  # CALL + SSTORE
        'pseudocode': 'function withdraw() { external_call(); state_change(); }',
        'source_code': None
    }
    
    # 匹配
    log.info("\n匹配测试合约...")
    matches = matcher.match_all(test_contract)
    
    if matches:
        log.info(f"\n✅ 匹配到 {len(matches)} 个漏洞:")
        for match in matches:
            log.info(f"\n  - {match['vulnerability_name']} ({match['severity']})")
            log.info(f"    置信度: {match['confidence']:.2%}")
            log.info(f"    触发深度扫描: {match['trigger_deep_scan']}")
            log.info(f"    匹配详情:")
            for key, value in match['match_details'].items():
                log.info(f"      {key}: {value:.2%}")
    else:
        log.info("  ✓ 无匹配")


async def test_integration():
    """集成测试"""
    log.info("\n" + "=" * 60)
    log.info("🔄 完整流程测试")
    log.info("=" * 60)
    
    from src.vulnerability_kb_v2 import initialize_kb_v2
    from src.smart_matcher_v2 import SmartMatcherV2
    
    # 1. 初始化系统
    kb = initialize_kb_v2()
    matcher = SmartMatcherV2(kb)
    
    # 2. 模拟新合约
    new_contract = {
        'address': '0xNEW_CONTRACT',
        'bytecode': '60806040f1556080604055ff',  # CALL + SSTORE + SELFDESTRUCT
        'pseudocode': 'function attack() { call(); sstore(); selfdestruct(); }',
        'source_code': None
    }
    
    log.info("\n[流程] 新合约 → 特征提取 → 智能匹配 → 深度扫描")
    
    # 3. 匹配
    matches = matcher.match_all(new_contract)
    
    log.info(f"\n✅ 匹配结果:")
    log.info(f"  - 匹配数: {len(matches)}")
    
    for match in matches:
        log.info(f"  - {match['vulnerability_name']}: {match['confidence']:.2%}")
        
        if match['trigger_deep_scan']:
            log.info(f"    🔬 触发深度扫描")
    
    # 4. 统计
    log.info(f"\n📊 最终统计:")
    stats = kb.get_stats()
    log.info(f"  - 知识库版本: {stats['version']}")
    log.info(f"  - 漏洞总数: {stats['total']}")


async def main():
    """主函数"""
    # 测试知识库 v2.0
    await test_kb_v2()
    
    # 测试特征提取
    await test_feature_extraction()
    
    # 测试智能匹配
    await test_smart_matcher()
    
    # 集成测试
    await test_integration()
    
    # 使用说明
    print("\n" + "=" * 60)
    print("📖 使用说明")
    print("=" * 60)
    print("""
1. 初始化知识库 v2.0:
   from src.vulnerability_kb_v2 import initialize_kb_v2
   kb = initialize_kb_v2()

2. 查询漏洞:
   vuln = kb.get_vulnerability("REENTRANCY_001")
   print(f"严重性: {vuln.severity.base}")
   print(f"CVSS: {vuln.severity.cvss_score}")

3. 搜索漏洞:
   critical = kb.search_by_severity("critical")
   reentrancy = kb.search_by_category("reentrancy")

4. 智能匹配:
   from src.smart_matcher_v2 import SmartMatcherV2
   matcher = SmartMatcherV2(kb)
   matches = matcher.match_all(contract_data)

5. 查看统计:
   stats = kb.get_stats()
   print(f"漏洞总数: {stats['total']}")
""")
    
    print("\n" + "=" * 60)
    print("🎯 v2.0 核心特性")
    print("=" * 60)
    print("""
✅ 企业级数据结构
  - CVSS 评分
  - 多层特征
  - 案例研究
  - 修复方案

✅ 多层特征提取
  - L1: 字节码特征
  - L2: 语义特征
  - L3: 行为特征
  - L4: 上下文特征

✅ 智能匹配引擎
  - 精确匹配
  - 模糊匹配
  - 语义匹配
  - 组合匹配

✅ 向后兼容
  - 自动导出 v1 格式
  - 无缝迁移
""")


if __name__ == '__main__':
    asyncio.run(main())
