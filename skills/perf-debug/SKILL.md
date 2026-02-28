---
name: perf-debug
description: "性能分析+系统化调试：内存泄漏检测、CPU分析、火焰图、7步调试协议。适用于任何Python项目。"
---

# 性能分析与调试 (Perf & Debug)

Python 性能分析 + 系统化调试协议。适用于任何项目。

## 何时触发
- 程序变慢、内存飙升、CPU 占满
- 需要找瓶颈、优化性能
- Bug 排查、错误定位
- 用户说"慢了"、"内存泄漏"、"为什么报错"

---

## 一、快速计时

```python
import time
from contextlib import contextmanager

@contextmanager
def timer(label: str = ""):
    """通用计时器，任何项目直接复制用。"""
    start = time.perf_counter()
    yield
    elapsed = time.perf_counter() - start
    print(f"{label}: {elapsed:.4f}s")

# 用法
with timer("数据处理"):
    process_data()
```

```bash
# 命令行计时
time python my_script.py

# 多次运行取平均
for i in $(seq 1 10); do
  /usr/bin/time -p python my_script.py 2>&1 | grep real
done
```

---

## 二、CPU 分析

### cProfile（内置，零依赖）
```bash
# 按累计时间排序，看 top 20
python -m cProfile -s cumulative my_script.py 2>&1 | head -30

# 保存到文件分析
python -m cProfile -o profile.prof my_script.py

# 分析
python3 -c "
import pstats
stats = pstats.Stats('profile.prof')
stats.sort_stats('cumulative')
stats.print_stats(20)
"
```

### line_profiler（逐行分析）
```bash
pip install line_profiler
```
```python
from line_profiler import LineProfiler

def find_bottleneck():
    profiler = LineProfiler()
    profiler.add_function(target_function)
    profiler.enable()
    target_function()
    profiler.disable()
    profiler.print_stats()
```

### 火焰图（可视化热点）
```bash
# py-spy：无需改代码，采样分析
pip install py-spy

# 分析脚本
py-spy record -o flame.svg -- python my_script.py

# 分析运行中的进程
py-spy record -o flame.svg --pid 12345

# 实时 top 视图
py-spy top --pid 12345
```

**火焰图怎么看：**
- X轴 = 函数名字母排序，宽度 = 占比（不是时间线）
- Y轴 = 调用栈深度，顶部 = 叶子函数（CPU 实际花的地方）
- 顶部宽条 = 热点函数（优先优化）
- GC 占比大 = 内存压力（减少对象创建）

---

## 三、内存分析

### tracemalloc（内置，零依赖）
```python
import tracemalloc

tracemalloc.start()

# ... 运行代码 ...

snapshot = tracemalloc.take_snapshot()
top = snapshot.statistics('lineno')
print("=== 内存 Top 10 ===")
for stat in top[:10]:
    print(stat)
```

### memory_profiler（逐行内存）
```bash
pip install memory_profiler
```
```python
from memory_profiler import profile

@profile
def load_data():
    data = []
    for i in range(1000000):
        data.append({'id': i, 'value': f'item_{i}'})
    return data
```

### 内存监控（长期运行进程）
```python
import os, psutil

def check_memory(label: str = ""):
    """打印当前进程内存，用于监控泄漏。"""
    proc = psutil.Process(os.getpid())
    mem = proc.memory_info()
    rss_mb = mem.rss / (1024 * 1024)
    print(f"[MEM] {label} RSS={rss_mb:.0f}MB")
    return rss_mb

# 定期检查，发现增长就告警
import threading
def memory_watchdog(threshold_mb: int = 1000, interval: int = 60):
    """后台线程监控内存，超阈值告警。"""
    def _watch():
        while True:
            mb = check_memory("watchdog")
            if mb > threshold_mb:
                print(f"⚠️ 内存超标: {mb:.0f}MB > {threshold_mb}MB")
            threading.Event().wait(interval)
    t = threading.Thread(target=_watch, daemon=True)
    t.start()
```

### 常见内存泄漏模式

| 模式 | 症状 | 修复 |
|------|------|------|
| 全局 list/dict 只增不删 | 内存持续增长 | 加 maxlen 或定期清理 |
| 大 DataFrame 全量加载 | 瞬间飙高 | 只读需要的列，子进程隔离 |
| multiprocessing.fork 不释放 | macOS 子进程内存不归还 | 用 subprocess.Popen |
| 线程只创建不回收 | 僵尸线程堆积 | ThreadPoolExecutor |
| 闭包捕获大对象 | 隐式引用 | weakref 或显式解引用 |
| 事件监听器不移除 | 累积回调 | 注册时记录，完成后移除 |

---

## 四、数据库性能

### SQLite 查询分析
```sql
-- SCAN = 全表扫描（慢）→ 需要索引
-- SEARCH USING INDEX = 用了索引（快）
EXPLAIN QUERY PLAN SELECT * FROM signals WHERE symbol = 'BTCUSDT';
```

### 慢查询定位
```python
import time

class QueryTimer:
    """包装 cursor，自动记录慢查询。"""
    def __init__(self, conn, threshold: float = 0.1):
        self.conn = conn
        self.threshold = threshold

    def execute(self, sql: str, params=None):
        start = time.perf_counter()
        result = self.conn.execute(sql, params or ())
        elapsed = time.perf_counter() - start
        if elapsed > self.threshold:
            print(f"⚠️ 慢查询 ({elapsed:.3f}s): {sql[:100]}")
        return result
```

---

## 五、负载测试

### API 端点测试
```bash
# 单次请求计时
curl -o /dev/null -s -w "HTTP %{http_code} | Total: %{time_total}s | TTFB: %{time_starttransfer}s\n" \
  http://localhost:8501/api/endpoint

# 20次取平均
for i in $(seq 1 20); do
  curl -o /dev/null -s -w "%{time_total}\n" http://localhost:8501/
done | awk '{sum+=$1; count++} END {printf "avg=%.3fs n=%d\n", sum/count, count}'

# Apache Bench（并发测试）
ab -n 100 -c 10 http://localhost:8501/
```

---

## 六、7步调试协议

遇到 bug 不要猜，按步骤来：

### Step 1: 复现
```
能稳定复现吗？
- 是 → Step 2
- 否 → 加日志，等下次出现
```

### Step 2: 定位范围
```
错误在哪个模块？
- 看 traceback 最后一行
- 二分法注释代码缩小范围
```

### Step 3: 检查数据
```python
# 打印关键变量的类型和值
print(f"type={type(x)}, value={x!r}")

# 数据库数据确认
# PRAGMA table_info(表名) — 确认列名
# SELECT * FROM 表 WHERE ... LIMIT 5 — 确认数据
```

### Step 4: 检查假设
```
你以为的 vs 实际的：
- 函数返回什么类型？→ print(type(result))
- 数据是什么单位？→ print(result) 看值域
- SQL 列名对吗？→ PRAGMA table_info
```

### Step 5: 最小复现
```python
# 写一个最小脚本复现问题
# 去掉所有无关代码
# 如果最小脚本没问题 → 问题在被去掉的部分
```

### Step 6: 修复
```
修复后：
- [ ] 原始 bug 不再出现
- [ ] 没有引入新问题
- [ ] py_compile 通过
```

### Step 7: 防复发
```
- [ ] 加了断言/检查防止同类错误
- [ ] 关键函数加了 docstring 标注返回类型和单位
- [ ] 写了注释说明为什么这样改
- [ ] 记录到教训文件（如果是新类型的错误）
```

---

## 七、性能优化决策树

```
程序慢了？
├── CPU 高 → cProfile → 找热点函数 → 优化算法/缓存
├── 内存高 → tracemalloc → 找大对象 → 子进程隔离/只读需要的列
├── IO 慢 → 
│   ├── 数据库 → EXPLAIN → 加索引/批量操作
│   ├── 网络 → 并发请求(asyncio/ThreadPool)
│   └── 文件 → 缓存/内存映射
└── 不确定 → py-spy top 看实时热点
```

---

## 八、Tips

- **先测量再优化** — 猜瓶颈在哪，错的概率 > 50%
- **优化热路径** — 80%时间花在20%代码上，优化那20%
- **p99 比平均重要** — 平均50ms但p99是2s = 有尾延迟问题
- **内存和CPU是不同问题** — 快代码可能泄漏内存，慢代码可能内存稳定
- **数据库通常是瓶颈** — 优化应用代码前先 EXPLAIN 慢查询
- **GC 暂停是真实的** — 火焰图里 GC 占比大 = 减少对象创建
