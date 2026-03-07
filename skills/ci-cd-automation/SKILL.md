---
name: ci-cd-automation
description: "CI/CD 自动化：测试、部署、回归验证。适用于任何需要持续集成和部署的项目。"
---

# CI/CD 自动化 (CI/CD Automation)

自动化测试、部署、回归验证，确保代码质量和快速交付。

## 何时触发
- 代码提交前自动检查
- 部署到测试/生产环境
- 定期回归测试
- 用户说"自动化测试"、"CI/CD"、"部署"、"回归"

---

## 一、可直接执行的脚本
- `scripts/run_core_regression.py`：运行当前项目核心回归（`py_compile` + `tests/test_integration.py` + `tests/test_scanner.py`）
- 用法：`python3 skills/ci-cd-automation/scripts/run_core_regression.py`

---

## 二、GitHub Actions 配置

### 基础工作流
```yaml
# .github/workflows/test.yml
name: Test Suite

on:
  push:
    branches: [ main, dev ]
  pull_request:
    branches: [ main ]
  schedule:
    - cron: '0 2 * * *'  # 每天凌晨2点回归

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ['3.10', '3.11', '3.12']
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v5
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Cache dependencies
      uses: actions/cache@v4
      with:
        path: ~/.cache/pip
        key: ${{ runner.os }}-pip-${{ hashFiles('requirements.txt') }}
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-cov ruff
    
    - name: Lint check
      run: |
        ruff check . || python -m py_compile src/*.py tests/*.py
    
    - name: Run tests
      run: |
        pytest tests/ -v --cov=src --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v4
      with:
        file: ./coverage.xml
```

### Foundry 测试工作流
```yaml
# .github/workflows/foundry.yml
name: Foundry Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
      with:
        submodules: recursive
    
    - name: Install Foundry
      uses: foundry-rs/foundry-toolchain@v1
    
    - name: Run Forge tests
      run: |
        cd test/poa
        forge test -vvv
    
    - name: Run Forge coverage
      run: |
        cd test/poa
        forge coverage --report lcov
```

---

## 二、本地 Pre-commit Hooks

### 安装 pre-commit
```bash
pip install pre-commit
```

### 配置文件
```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
        args: ['--maxkb=1000']
      - id: check-merge-conflict
  
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.9
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]
  
  - repo: local
    hooks:
      - id: pytest-check
        name: pytest-check
        entry: pytest
        language: system
        pass_filenames: false
        always_run: true
        args: [tests/, -v, --tb=short]
      
      - id: no-secrets
        name: no-secrets
        entry: bash -c 'grep -rn "sk-\|api_key\|password\|token" src/ tests/ && exit 1 || exit 0'
        language: system
        pass_filenames: false
```

### 启用
```bash
pre-commit install
# 手动运行所有检查
pre-commit run --all-files
```

---

## 三、自动化部署脚本

### 部署到测试环境
```bash
#!/bin/bash
# scripts/deploy_test.sh

set -e  # 遇错即停

echo "🚀 部署到测试环境..."

# 1. 拉取最新代码
git pull origin dev

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行迁移
python scripts/migrate_db.py

# 4. 运行测试
pytest tests/ -v

# 5. 重启服务
sudo systemctl restart scanner-test

# 6. 健康检查
sleep 5
curl -f http://localhost:8080/health || exit 1

echo "✅ 部署成功！"
```

### 部署到生产环境
```bash
#!/bin/bash
# scripts/deploy_prod.sh

set -e

echo "🚀 部署到生产环境..."

# 1. 确认当前分支
BRANCH=$(git branch --show-current)
if [ "$BRANCH" != "main" ]; then
    echo "❌ 必须在 main 分支部署"
    exit 1
fi

# 2. 确认测试通过
pytest tests/ -v || exit 1

# 3. 备份数据库
python scripts/backup_db.py

# 4. 拉取最新代码
git pull origin main

# 5. 安装依赖
pip install -r requirements.txt

# 6. 运行迁移
python scripts/migrate_db.py

# 7. 重启服务（零停机）
sudo systemctl reload scanner-prod

# 8. 健康检查
sleep 10
for i in {1..5}; do
    curl -f http://localhost:8080/health && break
    sleep 2
done

echo "✅ 生产部署成功！"
```

---

## 四、回归测试套件

### 每日回归测试
```python
# tests/test_regression.py
import pytest
from pathlib import Path

class TestRegression:
    """每日回归测试套件"""
    
    def test_scanner_basic_flow(self):
        """基础扫描流程"""
        from src.scanner import Scanner
        scanner = Scanner()
        report = scanner.scan("0x1234567890123456789012345678901234567890")
        assert "risk_score" in report
        assert "findings" in report
    
    def test_database_connection(self):
        """数据库连接"""
        from src.database import Database
        db = Database()
        assert db.conn is not None
        db.close()
    
    def test_poa_generation(self):
        """PoA 生成"""
        from src.agents.poa_agent import PoAAgent
        agent = PoAAgent()
        poa = agent.generate({
            "address": "0x1234567890123456789012345678901234567890",
            "vulnerabilities": [{"type": "reentrancy"}]
        })
        assert poa is not None
        assert "contract" in poa
    
    def test_validator_smoke(self):
        """验证器冒烟测试"""
        from src.validator import PoAValidator
        validator = PoAValidator()
        # 测试 RPC 连接
        assert len(validator.rpc_candidates) > 0
    
    @pytest.mark.slow
    def test_e2e_reentrancy(self):
        """端到端重入测试"""
        import subprocess
        result = subprocess.run(
            ["python3", "test_e2e_simplified.py"],
            capture_output=True,
            text=True,
            timeout=300
        )
        assert "全链路测试成功" in result.stdout
```

### 性能基准测试
```python
# tests/test_benchmark.py
import time
import pytest

class TestBenchmark:
    """性能基准测试"""
    
    def test_scan_performance(self):
        """扫描性能"""
        from src.scanner import Scanner
        scanner = Scanner()
        
        start = time.time()
        scanner.scan("0x1234567890123456789012345678901234567890")
        duration = time.time() - start
        
        # 单次扫描应在 30 秒内完成
        assert duration < 30, f"扫描耗时 {duration:.2f}s，超过 30s"
    
    def test_database_query_performance(self):
        """数据库查询性能"""
        from src.database import Database
        db = Database()
        
        start = time.time()
        results = db.execute("SELECT * FROM contracts LIMIT 1000")
        duration = time.time() - start
        
        # 1000 条查询应在 1 秒内完成
        assert duration < 1.0, f"查询耗时 {duration:.2f}s"
        db.close()
```

---

## 五、测试报告生成

### HTML 报告
```bash
# 生成 HTML 测试报告
pytest tests/ --html=reports/test_report.html --self-contained-html
```

### 覆盖率报告
```bash
# 生成覆盖率报告
pytest tests/ --cov=src --cov-report=html
# 查看报告
open htmlcov/index.html
```

### 自动化报告脚本
```python
# scripts/generate_test_report.py
import subprocess
import json
from datetime import datetime
from pathlib import Path

def run_tests():
    """运行测试并生成报告"""
    report_dir = Path("reports")
    report_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 运行测试
    result = subprocess.run(
        ["pytest", "tests/", "-v", "--json-report", 
         f"--json-report-file=reports/test_{timestamp}.json"],
        capture_output=True,
        text=True
    )
    
    # 解析报告
    report_file = report_dir / f"test_{timestamp}.json"
    if report_file.exists():
        with open(report_file) as f:
            data = json.load(f)
        
        summary = {
            "timestamp": timestamp,
            "total": data["summary"]["total"],
            "passed": data["summary"]["passed"],
            "failed": data["summary"]["failed"],
            "duration": data["duration"]
        }
        
        print(f"✅ 测试完成: {summary['passed']}/{summary['total']} 通过")
        print(f"⏱️  耗时: {summary['duration']:.2f}s")
        
        if summary["failed"] > 0:
            print(f"❌ {summary['failed']} 个测试失败")
            return False
    
    return True

if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)
```

---

## 六、持续监控

### 测试状态徽章
```markdown
# README.md
![Tests](https://github.com/user/repo/workflows/Test%20Suite/badge.svg)
![Coverage](https://codecov.io/gh/user/repo/branch/main/graph/badge.svg)
```

### Slack/Telegram 通知
```python
# scripts/notify_test_results.py
import requests
import os

def notify_telegram(message: str):
    """发送 Telegram 通知"""
    token = os.environ.get("TG_BOT_TOKEN")
    chat_id = os.environ.get("TG_CHAT_ID")
    
    if not token or not chat_id:
        return
    
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    requests.post(url, json={
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "Markdown"
    })

# 在 GitHub Actions 中使用
# - name: Notify on failure
#   if: failure()
#   run: python scripts/notify_test_results.py "❌ 测试失败"
```

---

## 七、快速检查清单

### 提交前
- [ ] `pytest tests/ -v` 全部通过
- [ ] `python -m py_compile src/*.py` 无语法错误
- [ ] `ruff check .` 或 `black --check .` 通过
- [ ] 无 hardcoded secrets
- [ ] 更新了相关文档

### 部署前
- [ ] 测试环境验证通过
- [ ] 数据库已备份
- [ ] 回滚方案已准备
- [ ] 健康检查端点正常

### 定期检查
- [ ] 每日回归测试通过
- [ ] 覆盖率 > 80%
- [ ] 性能基准未退化
- [ ] 依赖无安全漏洞

---

## 八、故障排查

### CI 失败常见原因
1. **依赖问题** → 检查 requirements.txt 版本
2. **环境变量缺失** → 在 GitHub Secrets 中配置
3. **超时** → 增加 timeout 或优化测试
4. **随机失败** → 检查并发/时间依赖

### 本地复现 CI 环境
```bash
# 使用 Docker 复现
docker run -it --rm -v $(pwd):/app python:3.11 bash
cd /app
pip install -r requirements.txt
pytest tests/ -v
```

---

## 九、最佳实践

1. **小步快跑** - 2. **测试先行** - 写代码前先写测试
3. **自动化一切** - 能自动化的都自动化
4. **快速失败** - 尽早发现问题
5. **可重复** - 任何人任何时候都能复现
6. **可回滚** - 部署失败能快速回滚
7. **监控告警** - 问题第一时间知道

---

## 十、工具推荐

| 工具 | 用途 | 安装 |
|------|------|------|
| pytest | 测试框架 | `pip install pytest` |
| pytest-cov | 覆盖率 | `pip install pytest-cov` |
| ruff | Linter | `pip install ruff` |
| black | 格式化 | `pip install black` |
| pre-commit | Git hooks | `pip install pre-commit` |
| tox | 多环境测试 | `pip install tox` |
| codecov | 覆盖率报告 | GitHub Action |
