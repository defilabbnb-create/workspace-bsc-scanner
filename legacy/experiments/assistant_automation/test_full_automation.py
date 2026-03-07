#!/usr/bin/env python3
"""全面自动化测试 - 让 122B 自己测试和优化"""
import sys
sys.path.insert(0, 'src')

from enhanced_assistant import EnhancedAssistant122B
import logging
import time

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)

log = logging.getLogger(__name__)


def test_scenario(assistant, scenario_name, message, expected_keywords):
    """测试一个场景"""
    print("\n" + "="*80)
    print(f"🧪 测试场景: {scenario_name}")
    print(f"📝 输入: {message}")
    print("="*80)
    
    start_time = time.time()
    
    try:
        response = assistant.chat(
            message=message,
            max_tokens=800,
            temperature=0.7,
            keep_history=False
        )
        
        elapsed = time.time() - start_time
        
        print(f"\n⏱️  响应时间: {elapsed:.2f} 秒")
        print(f"📊 回复长度: {len(response)} 字符")
        print("\n📤 Bot 回复:")
        print("-"*80)
        print(response[:500] + ("..." if len(response) > 500 else ""))
        print("-"*80)
        
        # 检查关键词
        success = all(kw in response for kw in expected_keywords)
        
        if success:
            print(f"✅ 测试通过 - 包含所有关键词")
        else:
            print(f"⚠️  测试部分通过 - 缺少某些关键词")
            missing = [kw for kw in expected_keywords if kw not in response]
            print(f"   缺少: {missing}")
        
        return {
            "scenario": scenario_name,
            "success": success,
            "elapsed": elapsed,
            "response_length": len(response)
        }
    
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return {
            "scenario": scenario_name,
            "success": False,
            "error": str(e)
        }


def main():
    """主测试流程"""
    print("\n" + "="*80)
    print("🚀 122B 全面自动化测试")
    print("="*80)
    
    # 创建助手
    assistant = EnhancedAssistant122B()
    
    # 测试场景
    test_cases = [
        {
            "name": "场景1: 优化并部署",
            "message": "优化这个项目并部署",
            "expected": ["执行", "部署", "成功"]
        },
        {
            "name": "场景2: 只优化不部署",
            "message": "优化这个项目",
            "expected": ["import", "streamlit"]
        },
        {
            "name": "场景3: 查看项目结构",
            "message": "分析项目结构",
            "expected": ["src", "dashboard"]
        },
        {
            "name": "场景4: 部署命令",
            "message": "如何部署到服务器",
            "expected": ["streamlit", "run"]
        },
        {
            "name": "场景5: 日常对话",
            "message": "你好，今天怎么样？",
            "expected": []  # 无特定要求
        }
    ]
    
    results = []
    
    # 执行测试
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n\n{'='*80}")
        print(f"进度: {i}/{len(test_cases)}")
        print(f"{'='*80}")
        
        result = test_scenario(
            assistant,
            test_case["name"],
            test_case["message"],
            test_case["expected"]
        )
        results.append(result)
        
        # 等待一下，避免过载
        if i < len(test_cases):
            print("\n⏳ 等待 3 秒...")
            time.sleep(3)
    
    # 生成测试报告
    print("\n\n" + "="*80)
    print("📊 测试报告")
    print("="*80)
    
    total = len(results)
    passed = sum(1 for r in results if r.get("success", False))
    failed = total - passed
    
    print(f"\n总测试数: {total}")
    print(f"✅ 通过: {passed}")
    print(f"❌ 失败: {failed}")
    print(f"📈 通过率: {passed/total*100:.1f}%")
    
    print("\n详细结果:")
    for r in results:
        status = "✅" if r.get("success", False) else "❌"
        elapsed = r.get("elapsed", 0)
        print(f"{status} {r['scenario']} - {elapsed:.2f}s")
    
    # 性能统计
    avg_time = sum(r.get("elapsed", 0) for r in results) / len(results)
    print(f"\n⏱️  平均响应时间: {avg_time:.2f} 秒")
    
    # 建议
    print("\n" + "="*80)
    print("💡 优化建议")
    print("="*80)
    
    if avg_time > 30:
        print("⚠️  响应时间较长，建议:")
        print("   - 减少 max_tokens")
        print("   - 优化提示词")
        print("   - 使用更快的模型")
    
    if failed > 0:
        print("⚠️  有测试失败，建议:")
        print("   - 检查提示词")
        print("   - 优化工具检测逻辑")
        print("   - 增强错误处理")
    
    if passed == total:
        print("🎉 所有测试通过！系统运行良好！")
    
    print("\n" + "="*80)
    print("测试完成")
    print("="*80)


if __name__ == "__main__":
    main()
