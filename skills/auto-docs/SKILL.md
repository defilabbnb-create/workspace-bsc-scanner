---
name: auto-docs
description: "文档生成：自动生成和维护 API 文档、架构图、变更日志。适用于任何需要保持文档同步的项目。"
---

# 文档生成 (Auto Docs)

自动生成和维护文档，确保文档与代码同步。

## 何时触发
- 新增 API
- 修改代码结构
- 发布新版本
- 用户说"文档"、"API 文档"、"架构图"、"变更日志"

---

## 一、可直接执行的脚本
- `scripts/generate_module_inventory.py`：扫描 `src/` 并生成 `docs/MODULE_INVENTORY.md`
- 用法：`python3 skills/auto-docs/scripts/generate_module_inventory.py`

---

## 二、API 文档自动生成

### FastAPI 自动文档
```python
# src/api.py
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI(
    title="BSC Scanner API",
    description="BSC 智能合约安全扫描 API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

class ScanRequest(BaseModel):
    address: str
    chain_id: int = 56
    include_poa: bool = False

class Finding(BaseModel):
    type: str
    severity: str
    description: str

class ScanResponse(BaseModel):
    address: str
    risk_score: int
    risk_level: str
    findings: List[Finding]
    poa_generated: bool

@app.post("/api/scan", response_model=ScanResponse, tags=["Scanner"])
async def scan_contract(request: ScanRequest):
    """
    扫描智能合约安全风险。
    
    - **address**: 合约地址
    - **chain_id**: 链 ID（默认 BSC: 56）
    - **include_poa**: 是否生成 PoA
    """
    return {
        "address": request.address,
        "risk_score": 85,
        "risk_level": "HIGH",
        "findings": [],
        "poa_generated": request.include_poa
    }

# 访问文档：
# http://localhost:8000/docs
# http://localhost:8000/redoc
```

### 从代码生成 Markdown API 文档
```python
# scripts/generate_api_docs.py
import ast
from pathlib import Path
from typing import List, Dict

class APIDocGenerator:
    """API 文档生成器"""
    
    def __init__(self, source_dir: str = "src"):
        self.source_dir = Path(source_dir)
    
    def extract_functions(self, file_path: Path) -> List[Dict]:
        """提取函数信息"""
        with open(file_path, 'r') as f:
            tree = ast.parse(f.read())
        
        functions = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 获取 docstring
                docstring = ast.get_docstring(node) or ""
                
                # 获取参数
                args = []
                for arg in node.args.args:
                    arg_info = {
                        "name": arg.arg,
                        "type": ast.unparse(arg.annotation) if arg.annotation else "Any"
                    }
                    args.append(arg_info)
                
                # 获取返回类型
                returns = ast.unparse(node.returns) if node.returns else "Any"
                
                functions.append({
                    "name": node.name,
                    "args": args,
                    "returns": returns,
                    "docstring": docstring,
                    "line": node.lineno
                })
        
        return functions
    
    def generate_markdown(self, output_path: str = "docs/API.md"):
        """生成 Markdown 文档"""
        output = Path(output_path)
        output.parent.mkdir(exist_ok=True)
        
        content = ["# API Documentation\n"]
        content.append(f"自动生成于: {Path(__file__).name}\n")
        content.append("\n---\n")
        
        # 扫描所有 Python 文件
        for py_file in sorted(self.source_dir.rglob("*.py")):
            if py_file.name.startswith("__"):
                continue
            
            functions = self.extract_functions(py_file)
            if not functions:
                continue
            
            relative_path = py_file.relative_to(self.source_dir)
            content.append(f"\n## {relative_path}\n")
            
            for func in functions:
                content.append(f"\n### `{func['name']}`\n")
                content.append(f"- **行号**: {func['line']}\n")
                content.append(f"- **返回**: `{func['returns']}`\n")
                
                if func['args']:
                    content.append("- **参数**:\n")
                    for arg in func['args']:
                        content.append(f"  - `{arg['name']}: {arg['type']}`\n")
                
                if func['docstring']:
                    content.append(f"\n{func['docstring']}\n")
                
                content.append("\n")
        
        output.write_text("".join(content))
        print(f"✅ API 文档已生成: {output}")

# 使用示例
if __name__ == "__main__":
    generator = APIDocGenerator()
    generator.generate_markdown()
```

---

## 二、架构图自动生成

### Mermaid 架构图
```python
# scripts/generate_architecture.py
from pathlib import Path
import ast
from collections import defaultdict

class ArchitectureGenerator:
    """架构图生成器"""
    
    def __init__(self, source_dir: str = "src"):
        self.source_dir = Path(source_dir)
        self.dependencies = defaultdict(set)
    
    def analyze_imports(self):
        """分析 import 依赖"""
        for py_file in self.source_dir.rglob("*.py"):
            if py_file.name.startswith("__"):
                continue
            
            relative_path = py_file.relative_to(self.source_dir)
            module_name = str(relative_path.with_suffix('')).replace('/', '.')
            
            try:
                with open(py_file, 'r') as f:
                    tree = ast.parse(f.read())
                
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            if alias.name.startswith('src.'):
                                self.dependencies[module_name].add(alias.name[4:])
                    elif isinstance(node, ast.ImportFrom):
                        if node.module and node.module.startswith('src.'):
                            self.dependencies[module_name].add(node.module[4:])
            except Exception as e:
                print(f"⚠️  解析失败 {py_file}: {e}")
    
    def generate_mermaid(self, output_path: str = "docs/architecture.md"):
        """生成 Mermaid 架构图"""
        self.analyze_imports()
        
        content = ["# 系统架构图\n\n"]
        content.append("```mermaid\n")
        content.append("graph TD\n")
        
        # 添加节点和边
        for module, deps in self.dependencies.items():
            module_id = module.replace('.', '_').replace('/', '_')
            content.append(f"    {module_id}[\"{module}\"]\n")
            
            for dep in deps:
                dep_id = dep.replace('.', '_').replace('/', '_')
                content.append(f"    {module_id} --> {dep_id}\n")
        
        content.append("```\n")
        
        # 添加模块说明
        content.append("\n## 模块说明\n\n")
        for module in sorted(self.dependencies.keys()):
            content.append(f"- **{module}**: 依赖 {len(self.dependencies[module])} 个模块\n")
        
        output = Path(output_path)
        output.parent.mkdir(exist_ok=True)
        output.write_text("".join(content))
        
        print(f"✅ 架构图已生成: {output}")

# 使用示例
if __name__ == "__main__":
    generator = ArchitectureGenerator()
    generator.generate_mermaid()
```

### Graphviz 架构图
```python
# scripts/generate_graphviz.py
from graphviz import Digraph
from pathlib import Path

class GraphvizArchitecture:
    def generate(self, modules: dict, output_path: str = "docs/architecture"):
        dot = Digraph(comment='System Architecture')
        dot.attr(rankdir='LR')
        
        # 分组
        with dot.subgraph(name='cluster_scanner') as c:
            c.attr(label='Scanner Layer')
            c.node('scanner', 'Scanner')
            c.node('orchestrator', 'MasterOrchestrator')
            c.node('validator', 'PoAValidator')
        
        with dot.subgraph(name='cluster_agents') as c:
            c.attr(label='Agent Layer')
            c.node('poa_agent', 'PoAAgent')
            c.node('synthesis', 'SynthesisAgent')
        
        with dot.subgraph(name='cluster_data') as c:
            c.attr(label='Data Layer')
            c.node('db', 'Database')
            c.node('cache', 'Cache')
        
        # 连接
        dot.edge('scanner', 'orchestrator')
        dot.edge('orchestrator', 'poa_agent')
        dot.edge('orchestrator', 'synthesis')
        dot.edge('scanner', 'validator')
        dot.edge('scanner', 'db')
        
        dot.render(output_path, format='png', cleanup=True)
        print(f"✅ 架构图已生成: {output_path}.png")
```

---

## 三、变更日志生成

### 从 Git 生成 CHANGELOG
```python
# scripts/generate_changelog.py
import subprocess
from pathlib import Path
from datetime import datetime

class ChangelogGenerator:
    """变更日志生成器"""
    
    def get_git_commits(self, since_tag: str = None, max_count: int = 50) -> list:
        """获取 Git commits"""
        cmd = ["git", "log", f"--max-count={max_count}", "--pretty=format:%h|%s|%an|%ad", "--date=short"]
        
        if since_tag:
            cmd.insert(2, f"{since_tag}..HEAD")
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        commits = []
        for line in result.stdout.strip().split('\n'):
            if '|' in line:
                parts = line.split('|', 3)
                if len(parts) == 4:
                    commits.append({
                        "hash": parts[0],
                        "message": parts[1],
                        "author": parts[2],
                        "date": parts[3]
                    })
        
        return commits
    
    def categorize_commits(self, commits: list) -> dict:
        """按类型分类 commits"""
        categories = {
            "Features": [],
            "Fixes": [],
            "Tests": [],
            "Docs": [],
            "Refactor": [],
            "Others": []
        }
        
        for commit in commits:
            message = commit["message"].lower()
            
            if any(prefix in message for prefix in ["feat:", "feature:"]):
                categories["Features"].append(commit)
            elif any(prefix in message for prefix in ["fix:", "bugfix:"]):
                categories["Fixes"].append(commit)
            elif any(prefix in message for prefix in ["test:", "tests:"]):
                categories["Tests"].append(commit)
            elif any(prefix in message for prefix in ["docs:", "doc:"]):
                categories["Docs"].append(commit)
            elif any(prefix in message for prefix in ["refactor:", "chore:"]):
                categories["Refactor"].append(commit)
            else:
                categories["Others"].append(commit)
        
        return categories
    
    def generate(self, output_path: str = "CHANGELOG.md", since_tag: str = None):
        """生成 CHANGELOG"""
        commits = self.get_git_commits(since_tag)
        categories = self.categorize_commits(commits)
        
        content = ["# Changelog\n\n"]
        content.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        if since_tag:
            content.append(f"## Changes since {since_tag}\n\n")
        else:
            content.append("## Recent Changes\n\n")
        
        for category, items in categories.items():
            if not items:
                continue
            
            content.append(f"### {category}\n\n")
            for commit in items:
                content.append(f"- `{commit['hash']}` {commit['message']} ({commit['author']}, {commit['date']})\n")
            content.append("\n")
        
        output = Path(output_path)
        output.write_text("".join(content))
        
        print(f"✅ CHANGELOG 已生成: {output}")

# 使用示例
if __name__ == "__main__":
    generator = ChangelogGenerator()
    generator.generate()
```

---

## 四、README 自动更新

### 项目统计更新
```python
# scripts/update_readme_stats.py
from pathlib import Path
import subprocess

class ReadmeUpdater:
    """README 统计更新器"""
    
    def get_project_stats(self) -> dict:
        """获取项目统计"""
        stats = {}
        
        # Python 文件数
        py_files = list(Path("src").rglob("*.py"))
        stats["python_files"] = len(py_files)
        
        # 代码行数
        total_lines = 0
        for py_file in py_files:
            try:
                total_lines += len(py_file.read_text().splitlines())
            except:
                pass
        stats["lines_of_code"] = total_lines
        
        # 测试数量
        test_files = list(Path("tests").rglob("test_*.py"))
        stats["test_files"] = len(test_files)
        
        # Commit 数量
        result = subprocess.run(
            ["git", "rev-list", "--count", "HEAD"],
            capture_output=True,
            text=True
        )
        stats["commits"] = result.stdout.strip()
        
        return stats
    
    def update_readme(self, readme_path: str = "README.md"):
        """更新 README 统计部分"""
        readme = Path(readme_path)
        if not readme.exists():
            print(f"⚠️  README 不存在: {readme_path}")
            return
        
        content = readme.read_text()
        stats = self.get_project_stats()
        
        # 替换统计占位符
        replacements = {
            "{{PYTHON_FILES}}": str(stats["python_files"]),
            "{{LINES_OF_CODE}}": f"{stats['lines_of_code']:,}",
            "{{TEST_FILES}}": str(stats["test_files"]),
            "{{COMMITS}}": str(stats["commits"]),
        }
        
        for placeholder, value in replacements.items():
            content = content.replace(placeholder, value)
        
        readme.write_text(content)
        print(f"✅ README 已更新: {readme_path}")
        print(f"   Python 文件: {stats['python_files']}")
        print(f"   代码行数: {stats['lines_of_code']:,}")
        print(f"   测试文件: {stats['test_files']}")

# README 模板中的占位符示例:
# ## 项目统计
# - Python 文件: {{PYTHON_FILES}}
# - 代码行数: {{LINES_OF_CODE}}
# - 测试文件: {{TEST_FILES}}
# - 总提交数: {{COMMITS}}
```

---

## 五、MkDocs 文档站点

### MkDocs 配置
```yaml
# mkdocs.yml
site_name: BSC Scanner Documentation
site_description: BSC 智能合约扫描器文档
site_author: Your Name

nav:
  - 首页: index.md
  - API 文档: API.md
  - 架构图: architecture.md
  - Changelog: CHANGELOG.md
  - 部署指南: deployment.md
  - 监控指南: monitoring.md

theme:
  name: material
  language: zh
  palette:
    scheme: slate
    primary: blue
    accent: cyan

plugins:
  - search
  - mkdocstrings:
      handlers:
        python:
          options:
            show_source: true
            show_root_heading: true

markdown_extensions:
  - pymdownx.highlight
  - pymdownx.superfences
  - admonition
  - toc:
      permalink: true
```

### 启动文档站点
```bash
# 安装 MkDocs
pip install mkdocs mkdocs-material mkdocstrings[python]

# 本地预览
mkdocs serve

# 构建静态站点
mkdocs build

# 部署到 GitHub Pages
mkdocs gh-deploy
```

---

## 六、自动化文档工作流

### GitHub Actions
```yaml
# .github/workflows/docs.yml
name: Generate Docs

on:
  push:
    branches: [main]
  schedule:
    - cron: '0 0 * * 0'  # 每周日更新文档

jobs:
  docs:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v5
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        pip install mkdocs mkdocs-material
        pip install fastapi pydantic
    
    - name: Generate API docs
      run: python scripts/generate_api_docs.py
    
    - name: Generate architecture
      run: python scripts/generate_architecture.py
    
    - name: Generate changelog
      run: python scripts/generate_changelog.py
    
    - name: Build docs
      run: mkdocs build
    
    - name: Deploy to GitHub Pages
      uses: peaceiris/actions-gh-pages@v3
      with:
        github_token: ${{ secrets.GITHUB_TOKEN }}
        publish_dir: ./site
```

---

## 七、文档检查清单

### API 文档
- [ ] 所有公开 API 都有文档
- [ ] 参数类型完整
- [ ] 返回值说明清晰
- [ ] 示例请求/响应完整

### 架构文档
- [ ] 模块依赖关系已更新
- [ ] 核心流程图已生成
- [ ] 数据流图准确

### 变更日志
- [ ] 每个版本都有记录
- [ ] 重要 breaking changes 已标注
- [ ] 修复和新增功能已分类

### README
- [ ] 安装说明最新
- [ ] 使用示例可运行
- [ ] 统计信息已更新
- [ ] 徽章状态正常

---

## 八、快速生成命令

```bash
# 1. 生成所有文档
python scripts/generate_api_docs.py
python scripts/generate_architecture.py
python scripts/generate_changelog.py

# 2. 更新 README
python scripts/update_readme_stats.py

# 3. 构建文档站点
mkdocs build

# 4. 本地预览
mkdocs serve
```

---

## 九、最佳实践

1. **文档即代码** - 文档和代码一起版本控制
2. **自动生成优先** - 能从代码生成的不要手写
3. **定期更新** - 至少每周自动更新一次
4. **保持简洁** - 文档要清晰，不要冗长
5. **示例可运行** - 所有示例代码都应可执行
