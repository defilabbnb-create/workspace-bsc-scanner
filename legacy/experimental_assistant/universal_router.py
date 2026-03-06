"""122B 全能助手配置 - 日常对话 + 代码 + 合约分析"""
import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass

log = logging.getLogger(__name__)


@dataclass
class ModelConfig:
    """模型配置"""
    name: str
    url: str
    max_tokens: int
    timeout: int
    priority: int


class UniversalRouter:
    """通用路由器 - 122B 优先处理所有任务"""
    
    def __init__(self):
        # 模型配置
        self.models = {
            "122b": ModelConfig(
                name="Qwen3.5-122B-9bit-finetuned",
                url="http://localhost:1234",
                max_tokens=4000,  # 增大 token 限制
                timeout=180,      # 增加超时时间
                priority=1
            ),
            "9b": ModelConfig(
                name="Qwen3.5-9B-9bit",
                url="http://localhost:1237",
                max_tokens=2000,
                timeout=60,
                priority=2
            ),
            "cloud": ModelConfig(
                name="Claude-Sonnet",
                url="cloud",
                max_tokens=8000,
                timeout=120,
                priority=3
            )
        }
        
        # 健康状态
        self.health_status = {
            "122b": {"available": True, "last_check": 0, "failures": 0},
            "9b": {"available": True, "last_check": 0, "failures": 0},
            "cloud": {"available": True, "last_check": 0, "failures": 0}
        }
        
        # 路由规则 - 122B 处理所有任务
        self.rules = {
            # 日常对话
            "chat": ["122b", "9b", "cloud"],
            "casual_talk": ["122b", "9b"],
            
            # 代码相关
            "code_generation": ["122b", "cloud"],
            "code_review": ["122b", "cloud"],
            "code_explanation": ["122b", "9b"],
            "debugging": ["122b", "cloud"],
            "refactoring": ["122b", "cloud"],
            
            # 合约分析
            "contract_analysis": ["122b", "cloud"],
            "security_audit": ["122b", "cloud"],
            "honeypot_detection": ["122b", "cloud"],
            
            # 指令理解
            "command_parsing": ["122b", "9b"],
            "task_planning": ["122b", "cloud"],
            
            # 知识问答
            "knowledge_query": ["122b", "9b"],
            "technical_explanation": ["122b", "cloud"],
            
            # 创意写作
            "creative_writing": ["122b", "cloud"],
            "documentation": ["122b", "9b"],
            
            # 数据分析
            "data_analysis": ["122b", "cloud"],
            "report_generation": ["122b", "cloud"],
            
            # 默认：所有任务都优先用 122B
            "default": ["122b", "9b", "cloud"]
        }
        
        # 任务类型自动识别关键词
        self.task_keywords = {
            "code_generation": ["写代码", "生成代码", "实现", "create", "implement", "write code"],
            "code_review": ["审查", "review", "检查代码", "优化"],
            "debugging": ["调试", "debug", "错误", "bug", "修复"],
            "contract_analysis": ["合约", "contract", "智能合约", "solidity"],
            "security_audit": ["安全", "审计", "漏洞", "security", "audit"],
            "honeypot_detection": ["蜜罐", "honeypot", "骗局"],
            "casual_talk": ["你好", "谢谢", "怎么样", "聊天"],
            "knowledge_query": ["什么是", "如何", "为什么", "what", "how", "why"],
        }
    
    def route(self, task_type: Optional[str] = None, prompt: Optional[str] = None) -> str:
        """
        智能路由
        
        Args:
            task_type: 明确的任务类型（可选）
            prompt: 用户输入（用于自动识别任务类型）
        
        Returns:
            模型ID
        """
        # 如果没有指定任务类型，尝试自动识别
        if not task_type and prompt:
            task_type = self._auto_detect_task(prompt)
        
        # 使用默认规则
        if not task_type:
            task_type = "default"
        
        # 获取候选模型列表
        candidates = self.rules.get(task_type, self.rules["default"])
        
        # 选择第一个可用的模型
        for model_id in candidates:
            if self._is_available(model_id):
                log.info(f"路由到模型: {model_id} (任务类型: {task_type})")
                return model_id
        
        # 如果都不可用，强制使用 122B
        log.warning(f"所有模型不可用，强制使用: 122b")
        return "122b"
    
    def _auto_detect_task(self, prompt: str) -> str:
        """自动检测任务类型"""
        prompt_lower = prompt.lower()
        
        for task_type, keywords in self.task_keywords.items():
            if any(kw in prompt_lower for kw in keywords):
                log.info(f"自动识别任务类型: {task_type}")
                return task_type
        
        return "default"
    
    def _is_available(self, model_id: str) -> bool:
        """检查模型是否可用"""
        import time
        status = self.health_status[model_id]
        
        if status["failures"] >= 3:
            if time.time() - status["last_check"] > 300:
                status["failures"] = 0
                status["last_check"] = time.time()
            else:
                return False
        
        return status["available"]
    
    def report_failure(self, model_id: str):
        """报告失败"""
        import time
        status = self.health_status[model_id]
        status["failures"] += 1
        status["last_check"] = time.time()
        
        log.warning(f"模型 {model_id} 失败次数: {status['failures']}")
        
        if status["failures"] >= 3:
            status["available"] = False
            log.error(f"模型 {model_id} 已标记为不可用")
    
    def report_success(self, model_id: str):
        """报告成功"""
        import time
        status = self.health_status[model_id]
        status["failures"] = 0
        status["available"] = True
        status["last_check"] = time.time()
    
    def get_model_config(self, model_id: str) -> ModelConfig:
        """获取模型配置"""
        return self.models[model_id]
    
    def get_status(self) -> Dict[str, Any]:
        """获取状态"""
        return {
            "models": {
                model_id: {
                    "name": config.name,
                    "url": config.url,
                    "priority": config.priority,
                    "available": self.health_status[model_id]["available"],
                    "failures": self.health_status[model_id]["failures"]
                }
                for model_id, config in self.models.items()
            },
            "rules": self.rules,
            "primary_model": "122b"
        }


# 使用示例
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    router = UniversalRouter()
    
    # 测试自动识别
    test_prompts = [
        "你好，今天天气怎么样？",
        "帮我写一个 Python 函数计算斐波那契数列",
        "这个合约是不是蜜罐？",
        "什么是区块链？",
        "帮我调试这段代码的错误",
    ]
    
    print("\n=== 任务类型自动识别测试 ===")
    for prompt in test_prompts:
        model_id = router.route(prompt=prompt)
        print(f"输入: {prompt}")
        print(f"路由: {model_id}\n")
    
    # 查看状态
    print("\n=== 路由器状态 ===")
    import json
    print(json.dumps(router.get_status(), indent=2, ensure_ascii=False))
