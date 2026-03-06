"""122B 全能助手客户端"""
import requests
import logging
from typing import Optional, List, Dict, Any
from universal_router import UniversalRouter

log = logging.getLogger(__name__)


class Assistant122B:
    """122B 全能助手 - 日常对话 + 代码 + 合约分析"""
    
    def __init__(self, router: Optional[UniversalRouter] = None):
        self.router = router or UniversalRouter()
        self.session = requests.Session()
        self.conversation_history = []
    
    def chat(
        self,
        message: str,
        task_type: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None,
        keep_history: bool = True
    ) -> str:
        """
        与助手对话
        
        Args:
            message: 用户消息
            task_type: 任务类型（可选，会自动识别）
            max_tokens: 最大token数
            temperature: 温度参数
            system_prompt: 系统提示词（可选）
            keep_history: 是否保持对话历史
        
        Returns:
            助手回复
        """
        # 路由到最佳模型
        model_id = self.router.route(task_type=task_type, prompt=message)
        config = self.router.get_model_config(model_id)
        
        log.info(f"使用模型: {config.name} ({model_id})")
        
        # 构建消息
        messages = []
        
        # 添加系统提示词
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        elif not self.conversation_history:
            # 默认系统提示词
            messages.append({
                "role": "system",
                "content": self._get_default_system_prompt()
            })
        
        # 添加历史对话（如果保持历史）
        if keep_history and self.conversation_history:
            messages.extend(self.conversation_history[-10:])  # 最多保留最近10轮
        
        # 添加当前消息
        messages.append({"role": "user", "content": message})
        
        # 调用模型
        try:
            if config.url == "cloud":
                response = self._call_cloud_model(
                    messages,
                    max_tokens or config.max_tokens,
                    temperature
                )
            else:
                response = self._call_local_model(
                    config.url,
                    messages,
                    max_tokens or config.max_tokens,
                    temperature,
                    config.timeout
                )
            
            # 更新历史
            if keep_history:
                self.conversation_history.append({"role": "user", "content": message})
                self.conversation_history.append({"role": "assistant", "content": response})
            
            # 报告成功
            self.router.report_success(model_id)
            
            return response
        
        except Exception as e:
            log.error(f"模型 {model_id} 调用失败: {e}")
            self.router.report_failure(model_id)
            
            # 尝试降级
            return self._fallback_chat(message, task_type, max_tokens, temperature, system_prompt, failed_model=model_id)
    
    def _fallback_chat(
        self,
        message: str,
        task_type: Optional[str],
        max_tokens: Optional[int],
        temperature: float,
        system_prompt: Optional[str],
        failed_model: str
    ) -> str:
        """降级处理"""
        # 获取候选模型
        candidates = self.router.rules.get(task_type or "default", self.router.rules["default"])
        
        # 找到下一个可用的模型
        for model_id in candidates:
            if model_id == failed_model:
                continue
            
            if self.router._is_available(model_id):
                log.info(f"降级到模型: {model_id}")
                config = self.router.get_model_config(model_id)
                
                try:
                    messages = [{"role": "user", "content": message}]
                    if system_prompt:
                        messages.insert(0, {"role": "system", "content": system_prompt})
                    
                    if config.url == "cloud":
                        return self._call_cloud_model(messages, max_tokens or config.max_tokens, temperature)
                    else:
                        return self._call_local_model(
                            config.url, messages,
                            max_tokens or config.max_tokens,
                            temperature, config.timeout
                        )
                except Exception as e:
                    log.error(f"降级模型 {model_id} 也失败: {e}")
                    continue
        
        raise Exception("所有模型都不可用")
    
    def _call_local_model(
        self,
        url: str,
        messages: List[Dict],
        max_tokens: int,
        temperature: float,
        timeout: int
    ) -> str:
        """调用本地模型"""
        payload = {
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False
        }
        
        response = self.session.post(
            f"{url}/v1/chat/completions",
            json=payload,
            timeout=timeout
        )
        response.raise_for_status()
        
        data = response.json()
        return data["choices"][0]["message"]["content"]
    
    def _call_cloud_model(
        self,
        messages: List[Dict],
        max_tokens: int,
        temperature: float
    ) -> str:
        """调用云端模型"""
        # TODO: 实现云端模型调用
        raise NotImplementedError("云端模型调用待实现")
    
    def _get_default_system_prompt(self) -> str:
        """获取默认系统提示词"""
        return """你是一个全能的 AI 助手，擅长：

1. **日常对话**：友好、自然地与用户交流
2. **代码开发**：编写、审查、调试、优化代码（Python、Solidity、JavaScript 等）
3. **智能合约分析**：安全审计、蜜罐检测、风险评估
4. **技术解答**：区块链、Web3、DeFi、加密货币等领域的知识
5. **指令理解**：准确理解用户意图，执行复杂任务

你的特点：
- 专业但不刻板，能听懂各种表达方式
- 代码质量高，注重安全和最佳实践
- 分析深入，能发现隐藏的问题
- 回答简洁，直击要点

请根据用户的需求，提供最合适的帮助。"""
    
    def clear_history(self):
        """清空对话历史"""
        self.conversation_history = []
        log.info("对话历史已清空")
    
    def get_history(self) -> List[Dict]:
        """获取对话历史"""
        return self.conversation_history.copy()
    
    def get_status(self) -> Dict[str, Any]:
        """获取助手状态"""
        return {
            "router_status": self.router.get_status(),
            "conversation_turns": len(self.conversation_history) // 2,
            "primary_model": "122b"
        }


# 使用示例
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    assistant = Assistant122B()
    
    print("\n" + "="*80)
    print("🤖 122B 全能助手")
    print("="*80)
    
    # 测试不同类型的对话
    test_cases = [
        ("你好，你能做什么？", None),
        ("帮我写一个 Python 函数，计算两个数的最大公约数", "code_generation"),
        ("这段代码有什么问题？\ndef add(a, b):\n    return a + b + 1", "code_review"),
        ("什么是智能合约的重入攻击？", "knowledge_query"),
    ]
    
    for i, (message, task_type) in enumerate(test_cases, 1):
        print(f"\n{'='*80}")
        print(f"测试 {i}: {message[:50]}...")
        print(f"任务类型: {task_type or '自动识别'}")
        print("-"*80)
        
        try:
            response = assistant.chat(message, task_type=task_type, max_tokens=300)
            print(f"回复: {response[:200]}...")
            print(f"✅ 成功")
        except Exception as e:
            print(f"❌ 失败: {e}")
    
    # 查看状态
    print(f"\n{'='*80}")
    print("📊 助手状态")
    print("="*80)
    
    status = assistant.get_status()
    print(f"主力模型: {status['primary_model']}")
    print(f"对话轮数: {status['conversation_turns']}")
    
    print("\n模型状态:")
    for model_id, info in status['router_status']['models'].items():
        status_icon = "✅" if info["available"] else "❌"
        print(f"  {status_icon} {model_id}: {info['name']}")
