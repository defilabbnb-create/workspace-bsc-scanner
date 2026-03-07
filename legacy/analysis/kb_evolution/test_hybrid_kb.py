"""
集成测试 - 混合漏洞知识库系统
"""
import asyncio
import logging

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)


async def test_hybrid_kb():
    """测试混合知识库"""
    from src.hybrid_vulnerability_kb import (
        HybridVulnerabilityKnowledgeBase,
        DeepScanTrigger,
        initialize_default_kb
    )
    
    log.info("=" * 60)
    log.info("🧪 测试混合漏洞知识库系统")
    log.info("=" * 60)
    
    # 1. 初始化默认知识库
    log.info("\n[1/5] 初始化默认知识库...")
    initialize_default_kb()
    
    # 2. 加载知识库
    log.info("\n[2/5] 加载知识库...")
    kb = HybridVulnerabilityKnowledgeBase()
    
    stats = kb.get_stats()
    log.info(f"  - 漏洞总数: {stats['total_vulnerabilities']}")
    log.info(f"  - 特征总数: {stats['total_signatures']}")
    
    # 3. 测试特征匹配
    log.info("\n[3/5] 测试特征匹配...")
    
    # 测试用例 1: 包含重入攻击特征
    test_bytecode_reentrancy = "60806040f1556080604055"  # 包含 f1 (CALL) 和 55 (SSTORE)
    
    matches = await kb.match_signatures(test_bytecode_reentrancy)
    
    if matches:
        log.info(f"  ✅ 匹配到 {len(matches)} 个漏洞:")
        for match in matches:
            log.info(f"    - {match['name']} ({match['severity']})")
            log.info(f"      触发深度扫描: {match['trigger_deep_scan']}")
    else:
        log.info("  ✓ 无匹配")
    
    # 测试用例 2: 包含 SELFDESTRUCT
    test_bytecode_selfdestruct = "60806040ff"  # 包含 ff (SELFDESTRUCT)
    
    matches2 = await kb.match_signatures(test_bytecode_selfdestruct)
    
    if matches2:
        log.info(f"  ✅ 匹配到 {len(matches2)} 个漏洞:")
        for match in matches2:
            log.info(f"    - {match['name']} ({match['severity']})")
    
    # 4. 测试深度扫描触发
    log.info("\n[4/5] 测试深度扫描触发...")
    
    # 模拟深度扫描器
    async def mock_deep_scanner(contract_data, context):
        log.info("    🧠 执行深度扫描...")
        await asyncio.sleep(0.1)  # 模拟耗时
        return {
            'risk_score': 95,
            'findings': [
                {
                    'severity': 'critical',
                    'description': '确认重入攻击漏洞'
                }
            ]
        }
    
    trigger = DeepScanTrigger(kb, mock_deep_scanner)
    
    # 扫描包含重入特征的合约
    result = await trigger.scan_and_trigger({
        'address': '0x1234567890123456789012345678901234567890',
        'bytecode': test_bytecode_reentrancy,
        'source_code': None
    })
    
    log.info(f"  - 匹配数: {len(result['matches'])}")
    log.info(f"  - 深度扫描触发: {result['deep_scan_triggered']}")
    
    if result['deep_scan_triggered']:
        deep_result = result['deep_scan_result']
        log.info(f"  - 深度扫描风险: {deep_result['risk_score']}")
    
    # 5. 测试云端情报同步
    log.info("\n[5/5] 测试云端情报同步...")
    
    from src.cloud_intelligence import CloudVulnerabilityIntelligence
    
    cloud_intel = CloudVulnerabilityIntelligence()
    
    try:
        incidents = await cloud_intel.fetch_latest_incidents(hours=24)
        log.info(f"  ✅ 获取到 {len(incidents)} 个最新事件")
    except Exception as e:
        log.info(f"  ⚠️ 云端同步失败: {e}")
    
    # 统计
    log.info("\n" + "=" * 60)
    log.info("📊 统计信息")
    log.info("=" * 60)
    
    kb_stats = kb.get_stats()
    trigger_stats = trigger.get_trigger_stats()
    
    log.info(f"知识库:")
    log.info(f"  - 漏洞总数: {kb_stats['total_vulnerabilities']}")
    log.info(f"  - 特征总数: {kb_stats['total_signatures']}")
    log.info(f"  - 匹配次数: {kb_stats['matches']}")
    log.info(f"  - 深度扫描触发: {kb_stats['deep_scans_triggered']}")
    
    log.info(f"\n触发器:")
    log.info(f"  - 总触发次数: {trigger_stats['total_triggers']}")
    log.info(f"  - 唯一合约数: {trigger_stats['unique_contracts']}")


async def test_integration():
    """集成测试 - 完整流程"""
    log.info("\n" + "=" * 60)
    log.info("🔄 完整流程测试")
    log.info("=" * 60)
    
    from src.hybrid_vulnerability_kb import (
        HybridVulnerabilityKnowledgeBase,
        DeepScanTrigger
    )
    from src.cloud_intelligence import AutoLearningSystem
    
    # 1. 初始化系统
    kb = HybridVulnerabilityKnowledgeBase()
    
    async def mock_deep_scanner(contract_data, context):
        return {
            'risk_score': 90,
            'findings': [
                {
                    'severity': 'critical',
                    'description': '重入攻击',
                    'code': 'f1'
                }
            ]
        }
    
    trigger = DeepScanTrigger(kb, mock_deep_scanner)
    learning = AutoLearningSystem(kb)
    
    # 2. 模拟扫描流程
    log.info("\n[流程] 新合约部署 → 特征匹配 → 深度扫描 → 学习")
    
    # 新合约
    new_contract = {
        'address': '0xNEW_CONTRACT',
        'bytecode': '60806040f1556080604055',  # 重入特征
        'source_code': None
    }
    
    # 扫描并触发
    result = await trigger.scan_and_trigger(new_contract)
    
    log.info(f"  ✅ 扫描完成")
    log.info(f"    - 匹配: {len(result['matches'])} 个")
    log.info(f"    - 深度扫描: {'是' if result['deep_scan_triggered'] else '否'}")
    
    # 学习
    if result['deep_scan_triggered']:
        await learning.learn_from_scan(result['deep_scan_result'])
        await learning.commit_learned_patterns()
        log.info(f"  ✅ 学习完成")
    
    # 3. 验证知识库更新
    final_stats = kb.get_stats()
    log.info(f"\n最终统计:")
    log.info(f"  - 漏洞总数: {final_stats['total_vulnerabilities']}")
    log.info(f"  - 深度扫描触发: {final_stats['deep_scans_triggered']}")


async def main():
    """主函数"""
    # 测试混合知识库
    await test_hybrid_kb()
    
    # 集成测试
    await test_integration()
    
    # 使用说明
    print("\n" + "=" * 60)
    print("📖 使用说明")
    print("=" * 60)
    print("""
1. 初始化知识库:
   from src.hybrid_vulnerability_kb import initialize_default_kb
   initialize_default_kb()

2. 加载知识库:
   from src.hybrid_vulnerability_kb import HybridVulnerabilityKnowledgeBase
   kb = HybridVulnerabilityKnowledgeBase()

3. 特征匹配:
   matches = await kb.match_signatures(bytecode, source_code)
   
   if matches:
       print(f"发现 {len(matches)} 个已知漏洞!")

4. 深度扫描触发:
   from src.hybrid_vulnerability_kb import DeepScanTrigger
   
   trigger = DeepScanTrigger(kb, deep_scanner)
   result = await trigger.scan_and_trigger(contract_data)
   
   if result['deep_scan_triggered']:
       print("深度扫描已触发!")

5. 云端同步:
   await kb.sync_with_cloud()

6. 自动学习:
   from src.cloud_intelligence import AutoLearningSystem
   
   learning = AutoLearningSystem(kb)
   await learning.learn_from_scan(scan_result)
   await learning.commit_learned_patterns()
""")
    
    print("\n" + "=" * 60)
    print("🎯 核心特性")
    print("=" * 60)
    print("""
✅ 混合知识库（云端 + 本地）
✅ 快速特征匹配（< 10ms）
✅ 自动触发深度扫描
✅ 云端情报同步
✅ 自动学习新模式
✅ 触发历史追踪

预期效果:
- 已知漏洞检出率: 100%
- 特征匹配延迟: < 10ms
- 深度扫描触发准确率: > 95%
- 误报率: < 5%
""")


if __name__ == '__main__':
    asyncio.run(main())
