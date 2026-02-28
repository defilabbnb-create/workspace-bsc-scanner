# DEV_RULES.md - 本地模型开发规范（每个任务必读）

## 环境（铁律）
- 项目路径: /Users/v188/workspace-bsc-scanner
- Python venv: /Users/v188/workspace-bsc-scanner/venv
- **所有命令必须先**: `cd /Users/v188/workspace-bsc-scanner && source venv/bin/activate`
- **绝对不要** `pip install --break-system-packages`，不要重建 venv
- 依赖已装好: web3, requests, aiohttp, streamlit, plotly, pandas, slither-analyzer, sqlite-utils, websockets, pytest
- GitHub/外部 API 需走代理；curl 测本地服务加 `--noproxy "*"`

## 写代码规范
- 直接写文件，不要先解释再写
- 一个任务一个文件，写完就测
- 测试: `python3 -c "from src.xxx import Xxx; print('OK')"`
- 类型标注用 Python 3.10+: `list[str]` 不是 `List[str]`
- f-string 格式化，pathlib 处理路径
- snake_case 函数/变量，PascalCase 类，UPPER_CASE 常量
- 公开函数必须有类型标注
- 简洁 docstring，不要写小说

## 禁止做
- ❌ bare except → 必须 `except Exception as e: log.warning(...)`
- ❌ 可变默认参数 `def bad(items=[])` → `def good(items=None)`
- ❌ `== None` → `is None`
- ❌ 字符串拼接 SQL → 参数化查询 `cursor.execute("...?", (val,))`
- ❌ `subprocess.run(f"...", shell=True)` → 用列表参数
- ❌ hardcoded secrets → `os.environ.get()`
- ❌ `from module import *`
- ❌ 全局可变状态
- ❌ 保留"以后可能用到"的代码

## 常见坑（别踩）
1. **macOS pip 报 externally-managed-environment** → 用 venv，别加 --break-system-packages
2. **asyncio.get_event_loop() 已废弃** → 用 `asyncio.get_running_loop()` 或 `asyncio.run()`
3. **signal.SIGINT 不是 asyncio.SIGINT** → `import signal` 用 `signal.SIGINT`
4. **sqlite3.Row 转 dict** → `dict(row)` 需要 `conn.row_factory = sqlite3.Row`
5. **Streamlit import 很慢** → 测试用 `python3 -c "import src.xxx"` 不要跑整个 app
6. **launchd plist** → 绝对路径，不用 ~ 或环境变量；KeepAlive 用 bool 不是 string
7. **Web3 调用可能超时** → 所有 RPC 调用走 BscChain._call() 带故障转移
8. **async 事件循环里不能跑同步阻塞** → 用 `loop.run_in_executor()`
9. **文件路径** → 绝对路径或 `Path(__file__).parent`，不硬编码相对路径
10. **JSON 输出** → `ensure_ascii=False` 保留中文
11. **子进程 stderr 不能写 /dev/null** → 必须写日志文件
12. **sed 批量替换后** → 必须 `python -m py_compile` 验证
13. **import 顺序** → `sys.path.insert` 必须在 `from src.xxx` 之前
14. **外部 API 返回的 ts** → 写 DB 前必须转统一格式
15. **大 DataFrame 操作** → 子进程隔离（fork→退出→内存归还）

## SQLite 规范
```python
# 标准连接配置（每次都用这个模式）
conn = sqlite3.connect(db_path, timeout=10)
conn.execute("PRAGMA journal_mode = WAL")
conn.execute("PRAGMA busy_timeout = 5000")
conn.execute("PRAGMA synchronous = NORMAL")
conn.row_factory = sqlite3.Row
```
- SQL 列名写之前先 `PRAGMA table_info(表名)` 确认
- INSERT 必须包含所有关键字段
- 只需最新值的表 PK 不要包含时间戳
- 取最新数据用 `ORDER BY ts DESC LIMIT 1`，不用 `MAX()` 聚合
- DB 定期清理，>2GB 做 VACUUM

## 极简哲学
- 衡量终态代码量，不是写了多少
- 改完总行数应该 ≤ 改前（或有充分理由）
- 三个问题：最小方案是什么？代码量减少了吗？能删什么？
- 不到3个用例不加抽象
- 单函数不建新文件
- 删掉被替代的旧代码

## 容错与隔离
- 单模块崩溃不影响主流程，要有降级和兜底
- 模块之间松耦合
- 参数外置、配置驱动，能改配置就不改代码
- 不要巨石文件，职责单一

## 项目结构
```
src/
  config.py        - 配置（RPC列表、路径、阈值）
  bsc_chain.py     - BSC链交互（纯公共RPC，多节点轮询）
  scanner.py       - 主扫描器（串联静态+AI+持久化）
  static_analyzer.py - 静态分析（模式匹配+Slither）
  ai_auditor.py    - AI审计（本地Qwen LLM）
  report.py        - 报告生成（JSON/Markdown）
  db.py            - SQLite持久化（WAL模式）
  monitor.py       - WebSocket新合约监听
  batch_scanner.py - 并发批量扫描
  dashboard.py     - Streamlit仪表盘
```

## 已有接口（直接用，不要重写）
- `BscChain()` → `.get_balance()`, `.get_bytecode()`, `.get_block()`, `.get_tx_receipt()`, `.get_contract_info()`
- `Scanner()` → `.scan(address, use_ai=True, save=True)` 返回 report dict
- `Database()` → `.save_scan()`, `.get_leaderboard()`, `.get_scan_history()`, `.get_stats()`, `.get_false_positive_rules()`
- `ReportGenerator` → `.generate()`, `.to_json()`, `.to_markdown()` 都是 staticmethod
- `Config` → `.BSC_RPCS`, `.BSC_WSS`, `.DB_PATH`, `.MAX_CONCURRENT`, `.LLM_BASE_URL`

## 提交规范
- 写完代码先测试 import 是否通过
- 不要 git commit，交给审查者
- 改前 `wc -l` 记录，改后对比

## 子任务超时处理策略（给监督者看）
- 5分钟未完成 → 查最近3条历史，判断状态
- 正在读文件/写代码/跑测试 → 正常，不干预
- 重复输出/循环报错/折腾环境 → steer 纠正方向
- steer 后2分钟仍无进展 → kill 重派
- 绝不盲目 kill 正在工作的任务
