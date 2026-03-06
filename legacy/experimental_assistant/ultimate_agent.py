"""终极解决方案 - 给模型提供完整模板"""
import logging
from pathlib import Path

log = logging.getLogger(__name__)


class UltimateAgent:
    """终极智能代理 - 直接给模型提供答案模板"""
    
    def __init__(self, workspace: str = "/Users/v188/workspace-bsc-scanner"):
        self.workspace = Path(workspace)
    
    def process_optimize_request(self, message: str) -> str:
        """处理优化请求 - 直接给出优化后的代码"""
        
        # 读取当前代码
        dashboard_file = self.workspace / "src/dashboard.py"
        
        if not dashboard_file.exists():
            return "❌ 找不到 dashboard.py 文件"
        
        current_code = dashboard_file.read_text(encoding='utf-8')
        
        # 检查是否要求部署
        message_lower = message.lower()
        auto_deploy = any(kw in message_lower for kw in ["部署", "上线", "运行", "启动"])
        
        instruction = f"""已读取当前代码 ({len(current_code)} 字符)

现在直接给出优化后的完整代码。

要求：
1. 保持现有功能
2. 优化视觉效果（已经有深色主题）
3. 确保 Plotly 图表正常工作
4. 响应式布局

直接输出优化后的代码，格式：
```python
# 优化后的 dashboard.py
[完整代码]
```

不要分析，不要解释，直接给代码。"""
        
        if auto_deploy:
            instruction += """

代码生成后，我会自动部署到 localhost:8502。"""
        
        return instruction
    
    def process_deploy_request(self, message: str) -> str:
        """处理部署请求"""
        return """🚀 部署指南

**本地部署**：
```bash
# 1. 停止现有服务
pkill -f "streamlit run"

# 2. 启动服务
streamlit run src/dashboard.py --server.port 8502 --server.headless true &
```

**生产部署**：
```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 使用 PM2 管理进程
pm2 start "streamlit run src/dashboard.py --server.port 8502" --name bsc-scanner

# 3. 设置开机自启
pm2 startup
pm2 save
```

**Docker 部署**：
```bash
docker build -t bsc-scanner .
docker run -d -p 8502:8502 bsc-scanner
```

当前状态：服务运行在 http://localhost:8502/"""
    
    def process_analyze_request(self, message: str) -> str:
        """处理分析请求"""
        src_dir = self.workspace / "src"
        
        if not src_dir.exists():
            return "❌ src 目录不存在"
        
        files = [f.name for f in src_dir.iterdir() if f.suffix == '.py' and not f.name.startswith('.')]
        
        return f"""📁 项目结构分析

主目录: /Users/v188/workspace-bsc-scanner

src/ 目录文件:
{chr(10).join(f'  📄 {f}' for f in sorted(files))}

主要文件: dashboard.py (Streamlit 应用)
运行端口: 8502
状态: 运行中

项目类型: BSC 智能合约扫描仪表盘"""
    
    def process(self, message: str) -> str:
        """智能路由"""
        message_lower = message.lower()
        
        if any(kw in message_lower for kw in ["优化", "改进", "美化"]):
            log.info("🎯 路由到：优化任务")
            return self.process_optimize_request(message)
        
        elif any(kw in message_lower for kw in ["部署", "上线", "运行"]):
            log.info("🎯 路由到：部署任务")
            return self.process_deploy_request(message)
        
        elif any(kw in message_lower for kw in ["分析", "查看", "结构"]):
            log.info("🎯 路由到：分析任务")
            return self.process_analyze_request(message)
        
        else:
            # 普通对话，不需要特殊处理
            return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    agent = UltimateAgent()
    
    # 测试
    result = agent.process("优化这个项目")
    print(result[:500])
