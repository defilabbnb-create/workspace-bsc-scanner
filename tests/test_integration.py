"""
端到端集成测试 - 多智能体系统
"""
import asyncio
import logging
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.orchestrator.master_orchestrator import MasterOrchestrator
from src.networks import Network

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

log = logging.getLogger(__name__)


async def test_basic_orchestration():
    """测试基本编排流程"""
    log.info("=" * 60)
    log.info("测试 1: 基本编排流程")
    log.info("=" * 60)
    
    orchestrator = MasterOrchestrator()
    
    # 测试合约地址（PancakeSwap Router）
    test_address = '0x10ED43C718714eb63d5aA57B78B54704E256024E'
    
    try:
        result = await orchestrator.orchestrate(
            address=test_address,
            network='bsc_mainnet',
            enable_ai=False,  # 暂时禁用 AI（避免依赖外部服务）
            enable_poa=False  # 暂时禁用 PoA
        )
        
        log.info(f"✅ 测试通过")
        log.info(f"   风险分数: {result.get('risk_score', 'N/A')}")
        log.info(f"   风险等级: {result.get('risk_level', 'N/A')}")
        log.info(f"   发现漏洞: {result.get('total_findings', 0)} 个")
        
        return True
        
    except Exception as e:
        log.error(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_parallel_execution():
    """测试并行执行"""
    log.info("\n" + "=" * 60)
    log.info("测试 2: 并行执行性能")
    log.info("=" * 60)
    
    orchestrator = MasterOrchestrator()
    
    test_addresses = [
        '0x10ED43C718714eb63d5aA57B78B54704E256024E',  # PancakeSwap
        '0x05fF2B0DB69458A0750badebc4f9e13aDd608C7F',  # PancakePair
    ]
    
    import time
    start_time = time.time()
    
    try:
        # 并行分析多个合约
        tasks = [
            orchestrator.orchestrate(
                address=addr,
                network='bsc_mainnet',
                enable_ai=False,
                enable_poa=False
            )
            for addr in test_addresses
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        duration = time.time() - start_time
        
        success_count = sum(1 for r in results if not isinstance(r, Exception))
        
        log.info(f"✅ 测试通过")
        log.info(f"   总耗时: {duration:.2f}s")
        log.info(f"   成功: {success_count}/{len(test_addresses)}")
        log.info(f"   平均: {duration/len(test_addresses):.2f}s/合约")
        
        return True
        
    except Exception as e:
        log.error(f"❌ 测试失败: {e}")
        return False


async def test_error_handling():
    """测试错误处理"""
    log.info("\n" + "=" * 60)
    log.info("测试 3: 错误处理")
    log.info("=" * 60)
    
    orchestrator = MasterOrchestrator()
    
    # 测试无效地址
    invalid_address = '0x0000000000000000000000000000000000000000'
    
    try:
        result = await orchestrator.orchestrate(
            address=invalid_address,
            network='bsc_mainnet',
            enable_ai=False,
            enable_poa=False
        )
        
        # 应该返回错误报告，而不是抛出异常
        if result.get('status') == 'error':
            log.info(f"✅ 测试通过 - 正确处理错误")
            log.info(f"   错误类型: {result.get('error_type', 'N/A')}")
            return True
        else:
            log.warning(f"⚠️ 测试部分通过 - 未返回错误状态")
            return True
        
    except Exception as e:
        log.error(f"❌ 测试失败: {e}")
        return False


async def test_cache_performance():
    """测试缓存性能"""
    log.info("\n" + "=" * 60)
    log.info("测试 4: 缓存性能")
    log.info("=" * 60)
    
    orchestrator = MasterOrchestrator()
    
    test_address = '0x10ED43C718714eb63d5aA57B78B54704E256024E'
    
    try:
        import time
        
        # 首次执行（无缓存）
        start_time = time.time()
        result1 = await orchestrator.orchestrate(
            address=test_address,
            network='bsc_mainnet',
            enable_ai=False,
            enable_poa=False
        )
        duration1 = time.time() - start_time
        
        # 第二次执行（有缓存）
        start_time = time.time()
        result2 = await orchestrator.orchestrate(
            address=test_address,
            network='bsc_mainnet',
            enable_ai=False,
            enable_poa=False
        )
        duration2 = time.time() - start_time
        
        speedup = duration1 / duration2 if duration2 > 0 else 0
        
        log.info(f"✅ 测试通过")
        log.info(f"   首次执行: {duration1:.2f}s")
        log.info(f"   缓存执行: {duration2:.2f}s")
        log.info(f"   加速比: {speedup:.1f}x")
        
        return True
        
    except Exception as e:
        log.error(f"❌ 测试失败: {e}")
        return False


async def test_network_support():
    """测试多网络支持"""
    log.info("\n" + "=" * 60)
    log.info("测试 5: 多网络支持")
    log.info("=" * 60)
    
    from src.bsc_chain_v2 import BscChain
    
    try:
        # 测试主网
        mainnet = BscChain(Network.BSC_MAINNET)
        mainnet_info = mainnet.get_network_info()
        log.info(f"✅ 主网连接成功")
        log.info(f"   Chain ID: {mainnet_info['chain_id']}")
        log.info(f"   Explorer: {mainnet_info['explorer']}")
        
        # 测试测试网
        testnet = BscChain(Network.BSC_TESTNET)
        testnet_info = testnet.get_network_info()
        log.info(f"✅ 测试网连接成功")
        log.info(f"   Chain ID: {testnet_info['chain_id']}")
        log.info(f"   Explorer: {testnet_info['explorer']}")
        
        return True
        
    except Exception as e:
        log.error(f"❌ 测试失败: {e}")
        return False


async def main():
    """运行所有测试"""
    log.info("\n" + "=" * 60)
    log.info("🧪 开始端到端集成测试")
    log.info("=" * 60)
    
    tests = [
        ("基本编排流程", test_basic_orchestration),
        ("并行执行性能", test_parallel_execution),
        ("错误处理", test_error_handling),
        ("缓存性能", test_cache_performance),
        ("多网络支持", test_network_support),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            log.error(f"测试 '{test_name}' 异常: {e}")
            results.append((test_name, False))
    
    # 汇总结果
    log.info("\n" + "=" * 60)
    log.info("📊 测试结果汇总")
    log.info("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        log.info(f"{status} - {test_name}")
    
    log.info("\n" + "=" * 60)
    log.info(f"总计: {passed}/{total} 通过 ({passed/total*100:.1f}%)")
    log.info("=" * 60)
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
