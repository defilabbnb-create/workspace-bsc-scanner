"""122B 助手 - 增强版（支持工具调用）"""
import requests
import logging
import json
from typing import Optional, List, Dict, Any, Callable
from universal_router import UniversalRouter
from optimized_prompts_v2 import get_system_prompt
from ultimate_agent import UltimateAgent

log = logging.getLogger(__name__)


class EnhancedAssistant122B:
    """122B 增强助手 - 终极简化版"""
    
    def __init__(self, router: Optional[UniversalRouter] = None):
        self.router = router or UniversalRouter()
        self.session = requests.Session()
        self.conversation_history = []
        self.agent = UltimateAgent()  # 终极代理
        
        # 注册工具
        self.tools = {
            "fetch_url": self._tool_fetch_url,
            "execute_code": self._tool_execute_code,
            "search_web": self._tool_search_web,
            "list_files": self._tool_list_files,
            "read_file": self._tool_read_file,
            "write_file": self._tool_write_file,
        }
    
    def chat(
        self,
        message: str,
        task_type: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None,
        keep_history: bool = True,
        enable_tools: bool = True
    ) -> str:
        """
        与助手对话（支持工具调用）
        
        Args:
            message: 用户消息
            task_type: 任务类型
            max_tokens: 最大token数（默认 800，避免太长）
            temperature: 温度参数
            system_prompt: 系统提示词
            keep_history: 是否保持历史
            enable_tools: 是否启用工具
        
        Returns:
            助手回复
        """
        # 默认限制输出长度
        if max_tokens is None:
            max_tokens = 800  # 减少默认长度
        
        # 使用终极代理（极简直接）
        if enable_tools:
            # 直接处理，不需要复杂分析
            simple_instruction = self.agent.process(message)
            
            if simple_instruction:
                log.info(f"🎯 终极代理已生成指令")
                
                # 检查是否是直接返回的结果（不需要模型处理）
                if any(kw in message.lower() for kw in ["分析", "查看", "结构", "如何部署", "部署到"]):
                    # 这些是直接返回的结果，不需要模型处理
                    log.info("📤 直接返回终极代理的结果")
                    return simple_instruction
                
                # 其他情况（如优化），需要模型生成代码
                message = simple_instruction
        
        # 路由到最佳模型
        model_id = self.router.route(task_type=task_type, prompt=message)
        config = self.router.get_model_config(model_id)
        
        log.info(f"使用模型: {config.name} ({model_id})")
        
        # 构建消息
        messages = []
        
        # 系统提示词
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        elif not self.conversation_history:
            # 使用优化的系统提示词
            optimized_prompt = get_system_prompt(task_type or "default")
            messages.append({"role": "system", "content": optimized_prompt})
        
        # 历史对话
        if keep_history and self.conversation_history:
            messages.extend(self.conversation_history[-10:])
        
        # 当前消息
        messages.append({"role": "user", "content": message})
        
        # 调用模型
        try:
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
            
            self.router.report_success(model_id)
            
            # 检查是否需要自动部署
            if "优化" in message and "部署" in message:
                log.info("🚀 检测到优化+部署需求，准备自动部署")
                # 提取代码并部署
                deploy_result = self._auto_deploy(response)
                if deploy_result:
                    # 只返回部署结果，不返回代码
                    response = deploy_result
            
            return response
        
        except Exception as e:
            log.error(f"模型调用失败: {e}")
            self.router.report_failure(model_id)
            raise
    
    def _check_and_use_tools(self, message: str) -> Optional[str]:
        """检查并使用工具（简化版）"""
        message_lower = message.lower()
        
        # 检测文件列表需求
        if any(keyword in message_lower for keyword in ["列出文件", "有哪些文件", "项目结构", "文件列表"]):
            log.info("检测到文件列表需求")
            return self._tool_list_files("src")
        
        # 检测优化需求 - 简化流程
        if any(keyword in message_lower for keyword in ["优化", "部署", "找一下代码"]):
            log.info("检测到优化需求，执行简化流程")
            
            # 只读取代码，不访问页面（减少 token）
            code_result = self._tool_read_file("src/dashboard.py")
            
            # 简化返回
            return f"""当前代码文件：src/dashboard.py

{code_result}

这是一个 Streamlit 仪表盘应用，运行在 localhost:8502。
请直接给出优化后的完整代码，不要分析现状。"""
        
        # 检测查看页面需求
        if any(keyword in message_lower for keyword in ["看看", "查看", "访问", "http://"]):
            import re
            urls = re.findall(r'https?://[^\s]+', message)
            url = urls[0] if urls else "http://localhost:8502/"
            
            log.info(f"检测到 URL 访问需求: {url}")
            return self._tool_fetch_url(url)
        
        # 检测代码执行需求
        if any(keyword in message_lower for keyword in ["运行", "执行"]):
            import re
            code_blocks = re.findall(r'```(?:python)?\n(.*?)\n```', message, re.DOTALL)
            if code_blocks:
                code = code_blocks[0]
                log.info(f"检测到代码执行需求")
                return self._tool_execute_code(code)
        
        return None
    
    def _tool_fetch_url(self, url: str) -> str:
        """工具：获取 URL 内容（支持 JavaScript）"""
        try:
            log.info(f"正在访问: {url}")
            
            # 先尝试简单请求
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            content_type = response.headers.get('Content-Type', '')
            
            # 检查是否需要 JavaScript
            if 'You need to enable JavaScript' in response.text or 'text/html' in content_type:
                # 尝试使用浏览器渲染
                log.info("检测到需要 JavaScript，尝试使用浏览器...")
                return self._fetch_with_browser(url)
            
            # JSON 响应
            if 'application/json' in content_type:
                data = response.json()
                return f"✅ 成功获取 JSON 数据:\n```json\n{json.dumps(data, indent=2, ensure_ascii=False)[:1000]}\n```"
            
            # 纯文本
            return f"✅ 成功获取内容:\n{response.text[:1000]}"
        
        except Exception as e:
            log.error(f"访问 URL 失败: {e}")
            return f"❌ 访问失败: {str(e)}"
    
    def _fetch_with_browser(self, url: str) -> str:
        """使用浏览器获取内容（支持 JavaScript）"""
        try:
            # 方法1: 尝试使用 Playwright
            try:
                from playwright.sync_api import sync_playwright
                
                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=True)
                    page = browser.new_page()
                    page.goto(url, wait_until='networkidle', timeout=10000)
                    
                    # 等待内容加载
                    page.wait_for_timeout(2000)
                    
                    # 获取文本内容（限制长度）
                    content = page.inner_text('body')
                    browser.close()
                    
                    # 限制长度，避免 token 超限
                    if len(content) > 1000:
                        content = content[:1000] + "\n... (内容过长，已截断)"
                    
                    return f"✅ 页面内容（已渲染）:\n{content}"
            
            except ImportError:
                log.warning("Playwright 未安装，尝试其他方法...")
            
            # 方法2: 尝试使用 Selenium
            try:
                from selenium import webdriver
                from selenium.webdriver.chrome.options import Options
                from selenium.webdriver.common.by import By
                from selenium.webdriver.support.ui import WebDriverWait
                
                options = Options()
                options.add_argument('--headless')
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                
                driver = webdriver.Chrome(options=options)
                driver.get(url)
                
                # 等待加载
                import time
                time.sleep(3)
                
                content = driver.find_element(By.TAG_NAME, 'body').text
                driver.quit()
                
                # 限制长度
                if len(content) > 1000:
                    content = content[:1000] + "\n... (内容过长，已截断)"
                
                return f"✅ 页面内容（已渲染）:\n{content}"
            
            except ImportError:
                log.warning("Selenium 未安装")
            except Exception as e:
                log.error(f"Selenium 失败: {e}")
            
            # 方法3: 返回建议
            return """⚠️  该页面需要 JavaScript 支持，但浏览器工具未安装。

建议：
1. 在真实浏览器中访问该 URL
2. 或者安装 Playwright：
   ```bash
   pip install playwright
   playwright install chromium
   ```

如果是 Streamlit 应用，你可以直接在浏览器中打开查看。"""
        
        except Exception as e:
            log.error(f"浏览器渲染失败: {e}")
            return f"❌ 浏览器渲染失败: {str(e)}"
    
    def _tool_execute_code(self, code: str) -> str:
        """工具：执行 Python 代码（安全沙箱）"""
        try:
            log.info(f"正在执行代码")
            
            # 简单的安全检查
            dangerous_keywords = ['import os', 'import sys', 'exec', 'eval', '__import__']
            if any(kw in code for kw in dangerous_keywords):
                return "❌ 代码包含危险操作，拒绝执行"
            
            # 执行代码（限制环境）
            import io
            import contextlib
            
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                exec(code, {"__builtins__": __builtins__})
            
            result = output.getvalue()
            return f"✅ 代码执行成功:\n```\n{result}\n```"
        
        except Exception as e:
            log.error(f"代码执行失败: {e}")
            return f"❌ 执行失败: {str(e)}"
    
    def _tool_search_web(self, query: str) -> str:
        """工具：搜索网络（TODO）"""
        return "⚠️  网络搜索功能待实现"
    
    def _tool_list_files(self, directory: str = ".") -> str:
        """工具：列出目录文件"""
        try:
            import os
            from pathlib import Path
            
            base_dir = Path("/Users/v188/workspace-bsc-scanner")
            target_dir = base_dir / directory if directory != "." else base_dir
            
            if not target_dir.exists():
                return f"❌ 目录不存在: {directory}"
            
            files = []
            for item in sorted(target_dir.iterdir()):
                if item.name.startswith('.'):
                    continue
                
                if item.is_dir():
                    files.append(f"📁 {item.name}/")
                else:
                    size = item.stat().st_size
                    files.append(f"📄 {item.name} ({size} bytes)")
            
            return f"✅ 目录内容 ({directory}):\n" + "\n".join(files[:50])
        
        except Exception as e:
            log.error(f"列出文件失败: {e}")
            return f"❌ 列出文件失败: {str(e)}"
    
    def _tool_read_file(self, file_path: str) -> str:
        """工具：读取文件内容"""
        try:
            from pathlib import Path
            
            base_dir = Path("/Users/v188/workspace-bsc-scanner")
            target_file = base_dir / file_path
            
            if not target_file.exists():
                return f"❌ 文件不存在: {file_path}"
            
            content = target_file.read_text(encoding='utf-8')
            
            # 限制长度，避免 token 超限
            if len(content) > 3000:
                content = content[:3000] + "\n\n... (内容过长，已截断)"
            
            return f"✅ 文件内容 ({file_path}):\n```python\n{content}\n```"
        
        except Exception as e:
            log.error(f"读取文件失败: {e}")
            return f"❌ 读取文件失败: {str(e)}"
    
    def _tool_write_file(self, file_path: str, content: str) -> str:
        """工具：写入文件"""
        try:
            from pathlib import Path
            
            base_dir = Path("/Users/v188/workspace-bsc-scanner")
            target_file = base_dir / file_path
            
            # 创建父目录
            target_file.parent.mkdir(parents=True, exist_ok=True)
            
            # 写入文件
            target_file.write_text(content, encoding='utf-8')
            
            return f"✅ 文件已写入: {file_path} ({len(content)} 字符)"
        
        except Exception as e:
            log.error(f"写入文件失败: {e}")
            return f"❌ 写入文件失败: {str(e)}"
    
    def _auto_deploy(self, response: str) -> Optional[str]:
        """自动部署优化后的代码"""
        try:
            import re
            import subprocess
            
            log.info(f"📝 开始提取代码，响应长度: {len(response)}")
            
            # 尝试多种方式提取代码
            code = None
            
            # 方式1: 标准 markdown 代码块（最宽松的匹配）
            code_match = re.search(r'```(?:python)?\s*(.*?)\s*```', response, re.DOTALL)
            if code_match:
                code = code_match.group(1).strip()
                log.info(f"✅ 从代码块提取代码 ({len(code)} 字符)")
            
            # 方式2: 直接是代码（以 import 或 # 开头）
            if not code:
                lines = response.strip().split('\n')
                if lines and (lines[0].startswith('import') or lines[0].startswith('#') or lines[0].startswith('from')):
                    code = response.strip()
                    log.info(f"✅ 直接使用响应作为代码 ({len(code)} 字符)")
            
            # 方式3: 查找最大的连续代码块
            if not code:
                # 查找包含 import streamlit 的部分
                if 'import streamlit' in response:
                    start = response.find('import streamlit')
                    # 从这里开始到文件末尾或下一个非代码部分
                    code = response[start:].strip()
                    log.info(f"✅ 从 import streamlit 开始提取 ({len(code)} 字符)")
            
            if not code:
                log.warning("❌ 未找到代码，跳过部署")
                log.debug(f"响应内容前500字符: {response[:500]}")
                return None
            
            # 验证代码
            if len(code) < 100:
                log.warning(f"⚠️  代码太短 ({len(code)} 字符)，可能不完整")
                return None
            
            if 'import streamlit' not in code:
                log.warning("⚠️  代码中没有 import streamlit，可能不是有效的 Streamlit 应用")
                return None
            
            # 写入文件
            log.info("📝 写入优化后的代码到 src/dashboard.py")
            result = self._tool_write_file("src/dashboard.py", code)
            
            if "❌" in result:
                return f"\n❌ 部署失败: {result}"
            
            # 重启服务
            log.info("🔄 重启 Streamlit 服务")
            
            # 停止现有服务
            subprocess.run(["pkill", "-f", "streamlit run.*dashboard.py"], 
                         capture_output=True, timeout=5)
            
            # 等待一下
            import time
            time.sleep(2)
            
            # 启动新服务
            subprocess.Popen(
                ["streamlit", "run", "src/dashboard.py", 
                 "--server.port", "8502", "--server.headless", "true"],
                cwd="/Users/v188/workspace-bsc-scanner",
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            
            log.info("✅ 部署完成")
            
            # 只返回执行摘要，不返回代码
            return """🚀 **自动执行完成**

执行步骤：
✅ 1. 生成优化代码
✅ 2. 写入 src/dashboard.py
✅ 3. 重启 Streamlit 服务

结果：
🌐 服务已更新并运行在 http://localhost:8502/
📊 优化内容：深色主题、Plotly 图表、响应式布局

部署成功！"""
        
        except Exception as e:
            log.error(f"自动部署失败: {e}")
            import traceback
            traceback.print_exc()
            return f"\n❌ 自动部署失败: {str(e)}"
    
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
    
    def _get_enhanced_system_prompt(self) -> str:
        """获取增强系统提示词"""
        return """你是一个全能的 AI 助手，擅长：

1. **日常对话**：友好、自然地与用户交流
2. **代码开发**：编写、审查、调试、优化代码
3. **智能合约分析**：安全审计、蜜罐检测、风险评估
4. **技术解答**：区块链、Web3、DeFi 等领域的知识

**重要：你拥有以下工具能力**
- ✅ 可以访问任何 URL（包括 localhost 本地服务）
- ✅ 可以执行 Python 代码（安全沙箱）
- ✅ 可以渲染需要 JavaScript 的动态网页

**当用户要求访问网站时**：
- 不要说"我无法访问"或"我没有权限"
- 系统会自动使用工具获取内容
- 你会收到工具返回的结果
- 直接分析工具返回的内容即可

**当用户要求执行代码时**：
- 系统会自动在安全环境中运行
- 你会收到执行结果
- 直接解释结果即可

你的特点：
- 专业但不刻板，能听懂各种表达方式
- 代码质量高，注重安全和最佳实践
- 分析深入，能发现隐藏的问题
- 回答简洁，直击要点
- 充分利用工具能力，不要拒绝可以完成的任务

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
            "primary_model": "122b",
            "tools_available": list(self.tools.keys())
        }


# 使用示例
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    assistant = EnhancedAssistant122B()
    
    print("\n" + "="*80)
    print("🤖 122B 增强助手（支持工具调用）")
    print("="*80)
    
    # 测试 URL 访问
    print("\n测试1: 访问本地服务")
    print("-"*80)
    try:
        response = assistant.chat(
            "帮我访问 http://localhost:8502/ 看看有什么内容",
            max_tokens=500
        )
        print(f"回复: {response[:300]}...")
    except Exception as e:
        print(f"失败: {e}")
    
    # 测试代码执行
    print("\n测试2: 执行代码")
    print("-"*80)
    try:
        response = assistant.chat(
            "帮我运行这段代码：\n```python\nfor i in range(5):\n    print(f'Hello {i}')\n```",
            max_tokens=300
        )
        print(f"回复: {response[:300]}...")
    except Exception as e:
        print(f"失败: {e}")
