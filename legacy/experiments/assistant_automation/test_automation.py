#!/usr/bin/env python3
"""测试完整自动化流程"""
import sys
sys.path.insert(0, 'src')

from enhanced_assistant import EnhancedAssistant122B
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)

# 创建助手
assistant = EnhancedAssistant122B()

# 测试消息
test_message = "优化这个项目并部署"

print("\n" + "="*80)
print(f"测试消息: {test_message}")
print("="*80)

# 执行
try:
    response = assistant.chat(
        message=test_message,
        max_tokens=800,
        temperature=0.7,
        keep_history=False
    )
    
    print("\n" + "="*80)
    print("Bot 回复:")
    print("="*80)
    print(response)
    print("\n")
    
except Exception as e:
    print(f"\n❌ 错误: {e}")
    import traceback
    traceback.print_exc()
