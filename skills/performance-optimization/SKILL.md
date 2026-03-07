---
name: performance-optimization
description: "性能优化：数据库查询、缓存策略、并发处理、内存优化。适用于任何需要持续优化的项目。"
---

# 性能优化 (Performance Optimization)

持续优化系统性能，提升吞吐量和响应速度。

## 何时触发
- 系统变慢
- 内存使用过高
- CPU 占用异常
- 用户说"性能"、"优化"、"加速"、"慢查询"

---

## 一、可直接执行的脚本
- `scripts/report_table_counts.py`：快速输出关键表行数，用于性能基线与容量观察
- 用法：`python3 skills/performance-optimization/scripts/report_table_counts.py`

---

## 二、性能分析

### Python 性能剖析
```python
# scripts/profile_app.py
import cProfile
import pstats
from pathlib import Path

class Profiler:
    """性能分析器"""
    
    def profile_function(self, func, *args, **kwargs):
        """分析单个函数"""
        profiler = cProfile.Profile()
        profiler.enable()
        
        result = func(*args, **kwargs)
        
        profiler.disable()
        stats = pstats.Stats(profiler)
        stats.sort_stats('cumulative')
        stats.print_stats(20)  # 打印前 20 个最耗时函数
        
        return result
    
    def profile_script(self, script_path: str, output_path: str = None):
        """分析整个脚本"""
        output = output_path or f"{Path(script_path).stem}.prof"
        
        import subprocess
        subprocess.run([
            "python", "-m", "cProfile", "-o", output, script_path
        ])
        
        # 生成可读报告
        stats = pstats.Stats(output)
        stats.sort_stats('cumulative')
        stats.print_stats(30)
        
        print(f"✅ 性能报告已保存: {output}")
        
    def analyze_memory(self, func, *args, **kwargs):
        """分析内存使用"""
        from memory_profiler import profile
        
        @profile
        def wrapped():
            return func(*args, **kwargs)
        
        return wrapped()

# 使用示例
if __name__ == "__main__":
    profiler = Profiler()
    
    # 分析扫描脚本
    profiler.profile_script("test_e2e_simplified.py")
```

### 行级性能分析
```python
# 使用 line_profiler
# pip install line_profiler

@profile
def slow_function():
    # 运行 kernprof -l -v script.py
    pass
```

---

## 二、数据库优化

### SQLite 查询优化
```python
# src/db_optimizer.py
import sqlite3
from pathlib import Path

class DBOptimizer:
    """数据库优化器"""
    
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
    
    def optimize_connection(self) -> sqlite3.Connection:
        """优化数据库连接"""
        conn = sqlite3.connect(str(self.db_path), timeout=10)
        
        # 关键 PRAGMA
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.execute("PRAGMA cache_size = -64000")  # 64MB
        conn.execute("PRAGMA temp_store = MEMORY")
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA foreign_keys = ON")
        
        return conn
    
    def analyze_query_plan(self, query: str, params: tuple = ()):
        """分析查询计划"""
        conn = self.optimize_connection()
        
        cursor = conn.execute(f"EXPLAIN QUERY PLAN {query}", params)
        plans = cursor.fetchall()
        
        print("查询计划:")
        for plan in plans:
            print(f"  {plan}")
            
            # 检查是否全表扫描
            if "SCAN" in str(plan) and "USING INDEX" not in str(plan):
                print("  ⚠️  检测到全表扫描，建议添加索引")
        
        conn.close()
    
    def create_missing_indexes(self):
        """创建缺失的索引"""
        conn = self.optimize_connection()
        
        indexes = [
            # 合约扫描表
            "CREATE INDEX IF NOT EXISTS idx_contracts_address ON contracts(address)",
            "CREATE INDEX IF NOT EXISTS idx_contracts_risk ON contracts(risk_level, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_contracts_created ON contracts(created_at)",
            
            # Findings 表
            "CREATE INDEX IF NOT EXISTS idx_findings_contract ON findings(contract_id)",
            "CREATE INDEX IF NOT EXISTS idx_findings_type ON findings(vulnerability_type)",
            
            # Signal 表
            "CREATE INDEX IF NOT EXISTS idx_signals_symbol ON signals(symbol)",
            "CREATE INDEX IF NOT EXISTS idx_signals_ts ON signals(ts)",
            "CREATE INDEX IF NOT EXISTS idx_signals_status ON signals(status)",
            
            # 复合索引
            "CREATE INDEX IF NOT EXISTS idx_contracts_risk_created ON contracts(risk_level, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_findings_contract_type ON findings(contract_id, vulnerability_type)",
        ]
        
        created = 0
        for index_sql in indexes:
            try:
                conn.execute(index_sql)
                created += 1
            except Exception as e:
                print(f"⚠️  创建索引失败: {e}")
        
        conn.commit()
        conn.close()
        
        print(f"✅ 创建了 {created} 个索引")
    
    def vacuum_if_needed(self):
        """按需 VACUUM"""
        size_mb = self.db_path.stat().st_size / (1024 * 1024)
        
        if size_mb > 1000:  # > 1GB
            print(f"数据库大小: {size_mb:.2f}MB，开始 VACUUM...")
            conn = self.optimize_connection()
            conn.execute("VACUUM")
            conn.close()
            
            new_size_mb = self.db_path.stat().st_size / (1024 * 1024)
            print(f"✅ VACUUM 完成: {size_mb:.2f}MB → {new_size_mb:.2f}MB")
    
    def analyze_table_sizes(self):
        """分析表大小"""
        conn = self.optimize_connection()
        
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        
        print("表大小统计:")
        for (table_name,) in tables:
            if table_name.startswith('sqlite_'):
                continue
            
            try:
                count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
                print(f"  {table_name}: {count:,} rows")
            except:
                pass
        
        conn.close()

# 使用示例
if __name__ == "__main__":
    optimizer = DBOptimizer("data/scanner.db")
    
    # 分析查询
    optimizer.analyze_query_plan(
        "SELECT * FROM contracts WHERE risk_level = ? ORDER BY created_at DESC LIMIT 100",
        ("HIGH",)
    )
    
    # 创建索引
    optimizer.create_missing_indexes()
    
    # 分析表大小
    optimizer.analyze_table_sizes()
```

---

## 三、缓存策略

### 内存缓存
```python
# src/cache_layer.py
from functools import lru_cache, wraps
from typing import Any, Optional
import time
import json
import hashlib

class TTLCache:
    """带 TTL 的内存缓存"""
    
    def __init__(self, ttl_seconds: int = 300, max_size: int = 1000):
        self.ttl = ttl_seconds
        self.max_size = max_size
        self.cache = {}
        self.timestamps = {}
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        if key not in self.cache:
            return None
        
        # 检查 TTL
        if time.time() - self.timestamps[key] > self.ttl:
            self.delete(key)
            return None
        
        return self.cache[key]
    
    def set(self, key: str, value: Any):
        """设置缓存"""
        # 检查大小限制
        if len(self.cache) >= self.max_size:
            # 删除最旧的 10%
            sorted_keys = sorted(self.timestamps.items(), key=lambda x: x[1])
            for old_key, _ in sorted_keys[:max(1, self.max_size // 10)]:
                self.delete(old_key)
        
        self.cache[key] = value
        self.timestamps[key] = time.time()
    
    def delete(self, key: str):
        """删除缓存"""
        self.cache.pop(key, None)
        self.timestamps.pop(key, None)
    
    def clear(self):
        """清空缓存"""
        self.cache.clear()
        self.timestamps.clear()
    
    def stats(self) -> dict:
        """缓存统计"""
        return {
            "size": len(self.cache),
            "max_size": self.max_size,
            "ttl": self.ttl
        }

# 全局缓存实例
_cache = TTLCache(ttl_seconds=300, max_size=1000)

def cached(ttl: int = 300):
    """缓存装饰器"""
    def decorator(func):
        cache = TTLCache(ttl_seconds=ttl)
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存 key
            key_data = {
                "func": func.__name__,
                "args": str(args),
                "kwargs": str(sorted(kwargs.items()))
            }
            key = hashlib.md5(json.dumps(key_data).encode()).hexdigest()
            
            # 尝试从缓存获取
            result = cache.get(key)
            if result is not None:
                print(f"✅ Cache hit: {func.__name__}")
                return result
            
            # 执行函数并缓存结果
            result = func(*args, **kwargs)
            cache.set(key, result)
            print(f"💾 Cache set: {func.__name__}")
            
            return result
        
        wrapper.cache = cache
        return wrapper
    return decorator

# 使用示例
@cached(ttl=600)  # 缓存 10 分钟

def get_contract_source(address: str) -> dict:
    """获取合约源码（缓存示例）"""
    # 模拟耗时 API 调用
    import time
    time.sleep(2)
    return {"address": address, "source": "contract ..."}

if __name__ == "__main__":
    # 第一次调用：从 API 获取
    result1 = get_contract_source("0x123")
    
    # 第二次调用：从缓存获取
    result2 = get_contract_source("0x123")
```

### Redis 缓存
```python
# src/redis_cache.py
import redis
import json
from typing import Any, Optional

class RedisCache:
    """Redis 缓存层"""
    
    def __init__(self, host='localhost', port=6379, db=0):
        self.client = redis.Redis(host=host, port=port, db=db, decode_responses=True)
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        value = self.client.get(key)
        if value:
            return json.loads(value)
        return None
    
    def set(self, key: str, value: Any, ttl: int = 300):
        """设置缓存"""
        self.client.setex(key, ttl, json.dumps(value))
    
    def delete(self, key: str):
        """删除缓存"""
        self.client.delete(key)
    
    def clear_pattern(self, pattern: str):
        """清理匹配模式的缓存"""
        keys = self.client.keys(pattern)
        if keys:
            self.client.delete(*keys)
            print(f"✅ 清理了 {len(keys)} 个缓存键")

# 使用示例
cache = RedisCache()
cache.set("contract:0x123", {"risk": "HIGH"}, ttl=600)
result = cache.get("contract:0x123")
```

---

## 四、并发优化

### 异步处理
```python
# src/async_optimizer.py
import asyncio
import aiohttp
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor

class AsyncOptimizer:
    """异步优化器"""
    
    async def fetch_multiple_urls(self, urls: List[str]) -> List[Dict]:
        """并发获取多个 URL"""
        async with aiohttp.ClientSession() as session:
            tasks = [self.fetch_url(session, url) for url in urls]
            return await asyncio.gather(*tasks, return_exceptions=True)
    
    async def fetch_url(self, session: aiohttp.ClientSession, url: str) -> Dict:
        """获取单个 URL"""
        try:
            async with session.get(url, timeout=10) as resp:
                return {
                    "url": url,
                    "status": resp.status,
                    "data": await resp.text()
                }
        except Exception as e:
            return {"url": url, "error": str(e)}
    
    async def scan_contracts_parallel(self, addresses: List[str], scanner) -> List[Dict]:
        """并发扫描合约"""
        # 限制并发数，避免资源耗尽
        semaphore = asyncio.Semaphore(10)
        
        async def scan_one(address):
            async with semaphore:
                return await scanner.scan_async(address)
        
        tasks = [scan_one(addr) for addr in addresses]
        return await asyncio.gather(*tasks, return_exceptions=True)

# CPU 密集型任务使用进程池
from multiprocessing import Pool

class CPUOptimizer:
    """CPU 优化器"""
    
    def process_contracts_parallel(self, contracts: List[str], process_func):
        """并行处理 CPU 密集型任务"""
        with Pool(processes=4) as pool:
            results = pool.map(process_func, contracts)
        return results
    
    def process_with_thread_pool(self, items: List, func, max_workers: int = 8):
        """使用线程池处理 I/O 密集型任务"""
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            results = list(executor.map(func, items))
        return results
```

---

## 五、内存优化

### 内存泄漏检测
```python
# scripts/check_memory_leak.py
import psutil
import gc
import tracemalloc
from pathlib import Path

class MemoryLeakDetector:
    """内存泄漏检测器"""
    
    def __init__(self):
        tracemalloc.start()
        self.process = psutil.Process()
        self.snapshots = []
    
    def take_snapshot(self, label: str = None):
        """拍摄内存快照"""
        snapshot = {
            "label": label or f"snapshot_{len(self.snapshots)}",
            "memory_mb": self.process.memory_info().rss / (1024 * 1024),
            "tracemalloc": tracemalloc.take_snapshot()
        }
        self.snapshots.append(snapshot)
        
        print(f"📸 内存快照 [{snapshot['label']}]: {snapshot['memory_mb']:.2f}MB")
        return snapshot
    
    def compare_snapshots(self, index1: int, index2: int):
        """比较两个快照"""
        snap1 = self.snapshots[index1]
        snap2 = self.snapshots[index2]
        
        diff_mb = snap2["memory_mb"] - snap1["memory_mb"]
        print(f"\n内存变化: {diff_mb:+.2f}MB")
        
        # 比较 tracemalloc
        top_stats = snap2["tracemalloc"].compare_to(snap1["tracemalloc"], 'lineno')
        
        print("\n内存分配 Top 10:")
        for stat in top_stats[:10]:
            print(f"  {stat}")
    
    def force_cleanup(self):
        """强制清理内存"""
        gc.collect()
        current_mb = self.process.memory_info().rss / (1024 * 1024)
        print(f"✅ GC 后内存: {current_mb:.2f}MB")

# 使用示例
if __name__ == "__main__":
    detector = MemoryLeakDetector()
    
    # 初始快照
    detector.take_snapshot("start")
    
    # 运行一些操作
    large_list = [i for i in range(1000000)]
    detector.take_snapshot("after_large_list")
    
    # 删除并清理
    del large_list
    detector.force_cleanup()
    detector.take_snapshot("after_cleanup")
    
    # 比较
    detector.compare_snapshots(0, 1)
    detector.compare_snapshots(1, 2)
```

### 流式处理大文件
```python
# ❌ 一次性读入整个文件
with open('large.json') as f:
    data = json.load(f)

# ✅ 流式处理
import json

def process_large_file(file_path: str):
    """流式处理大文件"""
    with open(file_path) as f:
        for line in f:
            item = json.loads(line)
            # 处理单行
            yield process_item(item)

# ✅ 分批处理数据库查询

def fetch_in_batches(conn, query: str, batch_size: int = 1000):
    """分批获取数据"""
    cursor = conn.execute(query)
    while True:
        batch = cursor.fetchmany(batch_size)
        if not batch:
            break
        yield batch
```

---

## 六、性能基准测试

### Benchmark 框架
```python
# tests/test_performance.py
import time
import pytest
from statistics import mean, median

class PerformanceBenchmark:
    """性能基准测试"""
    
    def benchmark(self, func, *args, iterations: int = 10, **kwargs):
        """运行基准测试"""
        times = []
        
        # 预热
        func(*args, **kwargs)
        
        # 正式测试
        for _ in range(iterations):
            start = time.perf_counter()
            func(*args, **kwargs)
            duration = time.perf_counter() - start
            times.append(duration)
        
        return {
            "mean": mean(times),
            "median": median(times),
            "min": min(times),
            "max": max(times),
            "iterations": iterations
        }

class TestPerformance:
    def test_scan_benchmark(self):
        """扫描性能基准"""
        from src.scanner import Scanner
        scanner = Scanner()
        benchmark = PerformanceBenchmark()
        
        result = benchmark.benchmark(
            scanner.scan,
            "0x1234567890123456789012345678901234567890",
            iterations=5
        )
        
        print(f"\n扫描性能:")
        print(f"  平均: {result['mean']:.3f}s")
        print(f"  中位: {result['median']:.3f}s")
        print(f"  最小: {result['min']:.3f}s")
        print(f"  最大: {result['max']:.3f}s")
        
        # 断言性能未退化
        assert result['mean'] < 30, f"平均扫描时间过长: {result['mean']:.3f}s"
    
    def test_db_query_benchmark(self):
        """数据库查询基准"""
        from src.database import Database
        db = Database()
        benchmark = PerformanceBenchmark()
        
        result = benchmark.benchmark(
            db.execute,
            "SELECT * FROM contracts WHERE risk_level = ? LIMIT 100",
            ("HIGH",),
            iterations=10
        )
        
        print(f"\n数据库查询性能:")
        print(f"  平均: {result['mean']*1000:.2f}ms")
        
        assert result['mean'] < 0.1, f"查询过慢: {result['mean']*1000:.2f}ms"
        db.close()
```

---

## 七、优化检查清单

### 数据库
- [ ] 所有高频查询都有索引
- [ ] 使用 WAL 模式
- [ ] 定期 VACUUM
- [ ] 无 N+1 查询
- [ ] 批量操作使用事务

### 缓存
- [ ] 热点数据已缓存
- [ ] TTL 设置合理
- [ ] 缓存命中率 > 70%
- [ ] 缓存大小受控

### 并发
- [ ] I/O 任务使用 async/await
- [ ] CPU 任务使用进程池
- [ ] 并发数有限制
- [ ] 无死锁风险

### 内存
- [ ] 大对象及时释放
- [ ] 使用生成器处理大数据
- [ ] 定期 GC
- [ ] 无明显内存泄漏

---

## 八、快速优化命令

```bash
# 1. 分析性能
python -m cProfile -s cumulative test_e2e_simplified.py

# 2. 检查内存
python -m memory_profiler scripts/check_memory_leak.py

# 3. 分析数据库
sqlite3 data/scanner.db "EXPLAIN QUERY PLAN SELECT * FROM contracts WHERE risk_level='HIGH'"

# 4. 运行 benchmark
pytest tests/test_performance.py -v -s

# 5. 生成火焰图
py-spy record -o profile.svg -- python test_e2e_simplified.py
```
