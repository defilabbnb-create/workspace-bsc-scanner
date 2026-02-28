---
name: db-mastery
description: "SQLite数据库专精：并发控制、性能优化、Schema设计、查询模式、运维。适用于任何SQLite项目。"
---

# SQLite 数据库专精 (DB Mastery)

SQLite 从入门到精通，覆盖并发、性能、设计、运维。适用于任何使用 SQLite 的项目。

## 何时触发
- 设计表结构、写 SQL 查询
- 调试慢查询、数据库锁
- 数据库运维（清理、备份、迁移）
- 用户说"数据库"、"SQL"、"表设计"、"查询优化"

---

## 一、连接配置（每次连接必设）

```python
import sqlite3

def get_conn(db_path: str) -> sqlite3.Connection:
    """标准连接配置 — 每个项目复制这个。"""
    conn = sqlite3.connect(db_path, timeout=10)
    conn.execute("PRAGMA journal_mode = WAL")       # 并发读写
    conn.execute("PRAGMA busy_timeout = 5000")       # 等5s再报BUSY
    conn.execute("PRAGMA foreign_keys = ON")         # 默认关！必须开
    conn.execute("PRAGMA synchronous = NORMAL")      # WAL下安全且快
    conn.execute("PRAGMA cache_size = -64000")       # 64MB缓存
    conn.execute("PRAGMA temp_store = MEMORY")       # 临时表在内存
    return conn
```

### 为什么每条都重要
| PRAGMA | 不设的后果 | 我们踩过的坑 |
|--------|-----------|-------------|
| journal_mode=WAL | 读写互斥，并发差 | 多进程锁DB，K线延迟3小时 |
| busy_timeout=5000 | 随机 SQLITE_BUSY 错误 | 写入静默失败 |
| foreign_keys=ON | 外键约束不生效 | 脏数据 |
| synchronous=NORMAL | 默认FULL太慢 | WAL下NORMAL够安全 |
| cache_size=-64000 | 默认缓存太小 | 大表查询慢 |

---

## 二、Schema 设计原则

### PK 设计
```sql
-- ✅ 只需最新值的表：不要包含时间戳做PK
CREATE TABLE tickers (
    symbol TEXT PRIMARY KEY,
    price REAL, volume REAL, market_cap REAL,
    updated_at INTEGER  -- 记录更新时间但不做PK
);

-- ✅ 需要历史的表：时间戳做PK的一部分
CREATE TABLE klines (
    symbol TEXT, interval TEXT, open_time INTEGER,
    open REAL, high REAL, low REAL, close REAL, volume REAL,
    PRIMARY KEY (symbol, interval, open_time)
);

-- ❌ 每轮ts不同导致INSERT OR REPLACE不生效
-- PK=(symbol,ts) + 每轮新ts = 无限膨胀
```

### 建表模板
```sql
CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    strategy TEXT NOT NULL,
    score REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK(status IN ('pending','pushed','blocked','expired')),
    ts INTEGER NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);

-- 索引：查询条件里的列
CREATE INDEX IF NOT EXISTS idx_signals_symbol ON signals(symbol);
CREATE INDEX IF NOT EXISTS idx_signals_ts ON signals(ts);
-- 复合索引：多列联合查询
CREATE INDEX IF NOT EXISTS idx_signals_sym_ts ON signals(symbol, ts);
```

### 铁律
- **写 SQL 前先 `PRAGMA table_info(表名)` 确认列名** — 不靠记忆
- **INSERT 必须包含所有关键字段** — 不要依赖默认值漏掉重要列
- **先查重再插入** — `INSERT OR IGNORE` 或先 SELECT 检查

---

## 三、查询模式

### 取最新值
```sql
-- ✅ 正确：ORDER BY + LIMIT
SELECT * FROM depth_snapshots
WHERE symbol = 'BTCUSDT'
ORDER BY ts DESC LIMIT 1;

-- ❌ 错误：MAX() 聚合取到历史极端值
SELECT MAX(bid_ask_ratio) FROM depth_snapshots
WHERE symbol = 'BTCUSDT';
```

### 聚合查询
```sql
-- 分组统计
SELECT strategy, COUNT(*) AS cnt,
       AVG(pnl_pct) AS avg_pnl,
       SUM(CASE WHEN pnl_pct > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS win_rate
FROM sim_trades
WHERE status = 'closed'
GROUP BY strategy
HAVING cnt >= 5
ORDER BY avg_pnl DESC;
```

### 窗口函数
```sql
-- 排名
SELECT symbol, pnl_pct,
       RANK() OVER (ORDER BY pnl_pct DESC) AS rank
FROM sim_trades WHERE status = 'closed';

-- 移动平均
SELECT ts, price,
       AVG(price) OVER (ORDER BY ts ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS ma7
FROM klines WHERE symbol = 'BTCUSDT';

-- 累计
SELECT ts, pnl_usdt,
       SUM(pnl_usdt) OVER (ORDER BY ts) AS cumulative_pnl
FROM sim_trades WHERE status = 'closed';
```

### CTE（可读的多步查询）
```sql
WITH daily AS (
    SELECT date(ts/1000, 'unixepoch') AS day,
           COUNT(*) AS signals,
           AVG(score) AS avg_score
    FROM signal_journal
    GROUP BY 1
),
trend AS (
    SELECT day, signals, avg_score,
           LAG(signals) OVER (ORDER BY day) AS prev_signals
    FROM daily
)
SELECT * FROM trend ORDER BY day DESC LIMIT 7;
```

---

## 四、性能优化

### EXPLAIN 看执行计划
```sql
-- SCAN = 全表扫描（慢）
-- SEARCH USING INDEX = 用了索引（快）
EXPLAIN QUERY PLAN
SELECT * FROM tickers WHERE symbol = 'BTCUSDT';
```

### 索引策略
```sql
-- 单列索引（最常用）
CREATE INDEX idx_col ON table(col);

-- 复合索引（等值在前，范围在后）
CREATE INDEX idx_sym_ts ON signals(symbol, ts);

-- 部分索引（只索引需要的行，更小更快）
CREATE INDEX idx_active ON signals(symbol) WHERE status = 'pending';

-- 表达式索引
CREATE INDEX idx_lower ON users(lower(name));

-- 检查未使用的索引（定期清理）
-- SQLite 没有 pg_stat_user_indexes，靠 EXPLAIN 判断
```

### 批量操作
```python
# ❌ 逐条插入（每条一个事务，极慢）
for row in rows:
    conn.execute("INSERT INTO t VALUES (?)", (row,))

# ✅ 批量事务（10-100x 快）
conn.execute("BEGIN")
conn.executemany("INSERT INTO t VALUES (?)", [(r,) for r in rows])
conn.commit()
```

---

## 五、并发控制

### WAL 模式下的规则
- 多个读 + 一个写 = OK
- 多个写 = 排队（busy_timeout 内等待）
- `BEGIN IMMEDIATE` 提前拿写锁，防死锁

### 多进程共享 SQLite
```python
# ✅ 每个进程/线程独立连接
# ❌ 不要跨线程共享 connection 对象

# ✅ 减少写入者数量，能合并的任务合并
# ✅ 写操作尽量短（BEGIN → 操作 → COMMIT，不要中间做计算）
# ✅ 长时间计算放在事务外面
```

### 常见错误
- ❌ 多进程同时写 → SQLITE_BUSY → 数据丢失
- ❌ 不设 busy_timeout → 随机失败
- ❌ 长事务（BEGIN 后做大量计算再 COMMIT）→ 锁住其他写入者

---

## 六、运维

### 清理策略
```python
# 按保留天数清理
cutoffs = {
    "tickers": 3,       # 只需最新，3天够
    "depth_snapshots": 7,
    "klines": None,     # 保留全部（回测需要）
}

for table, days in cutoffs.items():
    if days is None:
        continue
    cutoff_ms = int((time.time() - days * 86400) * 1000)
    conn.execute(f"DELETE FROM {table} WHERE ts < ?", (cutoff_ms,))
conn.commit()
```

### VACUUM
```python
# 删除数据不会缩小文件！必须 VACUUM
db_size = os.path.getsize(db_path) / (1024 * 1024)
if db_size > 2000:  # > 2GB
    conn.execute("VACUUM")
    # ⚠️ VACUUM 需要 2x 磁盘空间，确保有余量
    # ⚠️ VACUUM 期间锁住整个数据库

# 增量回收（不锁全库）
conn.execute("PRAGMA auto_vacuum = INCREMENTAL")
conn.execute("PRAGMA incremental_vacuum(1000)")  # 回收1000页
```

### 备份
```bash
# ✅ 安全备份（不怕写入中）
sqlite3 mydb.sqlite ".backup backup.sqlite"

# ✅ VACUUM INTO（3.27+，创建独立副本）
sqlite3 mydb.sqlite "VACUUM INTO 'backup.sqlite'"

# ❌ 直接 cp（写入中会损坏）
# ❌ 忘记 -wal 和 -shm 文件
```

### 健康检查
```sql
-- 完整性检查
PRAGMA integrity_check;

-- 表大小
SELECT name, COUNT(*) as rows FROM sqlite_master
WHERE type='table'
GROUP BY name;

-- 数据库大小
PRAGMA page_count;
PRAGMA page_size;
-- 总大小 = page_count * page_size
```

---

## 七、数据类型注意

- SQLite 是类型亲和，不是严格类型 — INTEGER 列能存 "hello"
- 没有原生 DATE/TIME — 用 TEXT(ISO8601) 或 INTEGER(Unix timestamp)
- 没有 BOOLEAN — 用 INTEGER 0/1
- REAL 是 8字节浮点 — 有精度问题，金额用 INTEGER 存分
- `STRICT` 表（3.37+）可以强制类型检查

---

## 八、迁移模式

```sql
-- 加列（最安全的 schema 变更）
ALTER TABLE signals ADD COLUMN source TEXT DEFAULT 'unknown';

-- 改列类型/删列 → 必须重建表
BEGIN;
CREATE TABLE signals_new (...);  -- 新结构
INSERT INTO signals_new SELECT ... FROM signals;
DROP TABLE signals;
ALTER TABLE signals_new RENAME TO signals;
COMMIT;
```
