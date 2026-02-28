---
name: dev-standards
description: "Python开发规范+安全审计+极简哲学。适用于任何Python项目的编码标准、代码审查、安全检查、代码瘦身。"
---

# 开发规范 (Dev Standards)

通用 Python 开发规范，融合 PEP8、安全审计、极简哲学。适用于任何项目。

## 何时触发
- 写新代码、重构、code review
- 安全审计、依赖检查
- 代码瘦身、删除废代码
- 用户说"检查下代码质量"、"安全吗"、"能不能精简"

---

## 一、Python 编码规范

### 风格
- 4空格缩进，行宽 88（Black）或 79（严格PEP8）
- snake_case 函数/变量，PascalCase 类，UPPER_CASE 常量
- import 顺序：stdlib → 第三方 → 本地，组内字母排序

### 必须做
```python
# ✅ 类型标注（公开函数必须）
def fetch_data(symbol: str, limit: int = 100) -> list[dict]:
    ...

# ✅ f-string
msg = f"处理 {symbol}，共 {count} 条"

# ✅ pathlib
from pathlib import Path
config = Path.home() / ".config" / "app.json"

# ✅ context manager
with open("file.txt") as f:
    data = f.read()

# ✅ dataclass 做数据容器
from dataclasses import dataclass
@dataclass
class Signal:
    symbol: str
    strategy: str
    score: float
    ts: int

# ✅ enumerate/zip
for i, item in enumerate(items):
    ...
```

### 禁止做
```python
# ❌ 可变默认参数（共享 bug）
def bad(items=[]):  ...
def good(items=None):
    items = items or []

# ❌ bare except（吞掉所有错误）
except:  ...
except Exception as e:  # ✅ 必须指定类型
    log.warning(f"失败: {e}")

# ❌ == None
if x == None:  ...
if x is None:  # ✅

# ❌ 字符串拼接循环
result = ""
for s in items: result += s  # O(n²)
result = "".join(items)  # ✅ O(n)

# ❌ from module import *
# ❌ 全局可变状态
# ❌ hardcoded secrets
```

### 提交前检查
```bash
# 语法验证（必须）
python -m py_compile your_file.py

# 测试
python -m pytest tests/ -v

# 格式检查
ruff check . --fix 2>/dev/null || python -m black --check .
```

### Docstring 规范
```python
def process_signal(symbol: str, score: float) -> bool:
    """处理交易信号并决定是否推送。

    Args:
        symbol: 交易对，如 "BTCUSDT"
        score: 数据评分 0-10

    Returns:
        True 如果推送成功

    Raises:
        ValueError: score 超出范围
    """
```

---

## 二、安全审计

### 快速检查清单
- [ ] 无 hardcoded secrets（API key/token/password）
- [ ] 无 bare except
- [ ] SQL 用参数化查询，不拼接字符串
- [ ] 文件路径不拼接用户输入
- [ ] subprocess 用列表参数，不用 shell=True
- [ ] 敏感数据不写日志
- [ ] .env 不提交 git（.gitignore）
- [ ] 依赖定期 `pip audit` 或 `safety check`

### SQL 注入防护
```python
# ❌ 字符串拼接（注入漏洞）
cursor.execute(f"SELECT * FROM users WHERE name = '{name}'")

# ✅ 参数化查询
cursor.execute("SELECT * FROM users WHERE name = ?", (name,))
```

### 命令注入防护
```python
# ❌ shell=True + 用户输入
subprocess.run(f"ls {user_input}", shell=True)

# ✅ 列表参数
subprocess.run(["ls", sanitized_path])
```

### Secrets 管理
```python
# ❌
API_KEY = "sk-1234567890"

# ✅
import os
API_KEY = os.environ.get("API_KEY")
if not API_KEY:
    raise RuntimeError("API_KEY not configured")
```

### 审计报告格式
```
## 安全审计报告

### 🔴 严重（必须修）
1. [注入] SQL拼接 — file.py:42
   修复: 改参数化查询

### 🟡 高危（应该修）
1. [访问控制] 无鉴权检查 — api.py:15

### 🟢 建议
1. [配置] 缺少安全头
```

---

## 三、极简哲学 (Reducing Entropy)

### 核心原则
> 衡量终态代码量，不是写了多少。写50行删200行 = 净赢。

### 三个问题
1. **最小的解决方案是什么？** — 不是最小改动，是最小结果
2. **改完总代码量减少了吗？** — 改前改后数行数
3. **能删什么？** — 每次改动都是删除的机会

### 红旗词
| 说法 | 真相 | 反问 |
|------|------|------|
| "保留现有的" | 现状偏见 | "总代码量是指标，不是改动量" |
| "增加灵活性" | 投机泛化 | "灵活给谁？现在需要吗？" |
| "更好的分离" | 更多文件=更多代码 | "分离不免费，值多少行？" |
| "以后可能用到" | YAGNI | "删了，git 记得" |
| "更容易理解" | 更多≠更容易 | "14个东西不比2个容易" |

### 删除清单（每次重构必做）
- [ ] 改前改后数行数了吗？
- [ ] 删掉了所有被替代的旧代码吗？
- [ ] 删掉了不再需要的抽象层吗？
- [ ] 合并了太小的独立文件吗？
- [ ] 删掉了废代码的测试吗？
- [ ] 清理了死 import 吗？

### 快速瘦身模式
| 模式 | 操作 |
|------|------|
| 只转发的 wrapper | 内联 |
| 只有2个配置的 config 文件 | 环境变量 |
| 只有1个函数的 utils 文件 | 移到使用处 |
| 只有1个实现的接口 | 删接口 |
| 解释显而易见的注释 | 删注释 |
| "以防万一"的代码 | 删，git 记得 |

### 绝对不做
- ❌ 保留"以后可能用到"的代码
- ❌ 不到3个用例就加抽象
- ❌ 单函数建新文件
- ❌ 因为"有人写了"就保留
- ❌ 不数行数就说"更好了"
- ❌ 重构完没删任何东西

---

## 四、代码审查 Checklist

### 每次 review 必查
- [ ] 语法通过 `py_compile`
- [ ] 无 bare except
- [ ] 无 hardcoded secrets
- [ ] SQL 参数化
- [ ] 公开函数有类型标注
- [ ] 函数返回值类型明确（不确定先 print(type(x)) 确认）
- [ ] 数据单位在注释中标注
- [ ] 改后总行数 ≤ 改前（或有充分理由）
- [ ] 删掉了被替代的旧代码

### Python 特有
- [ ] 无可变默认参数
- [ ] context manager 管理资源
- [ ] f-string 格式化
- [ ] pathlib 处理路径
