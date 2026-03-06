# DECISIONS.md

## 架构决策

### 1. 主扫描路径
- 决定：`Scanner` 保持对外同步接口
- 实现：内部通过 `asyncio.run(self.orchestrator.orchestrate(...))` 调用 `MasterOrchestrator`
- 原因：保留旧调用方兼容性，同时让 orchestrator 成为真实策略中心

### 2. 编排中心化
- 决定：`MasterOrchestrator` 负责把 planning 输出解析成真实 agent 执行计划
- 原因：避免 planner 只输出字符串却无法真正执行

### 3. SymbolicAgent 策略
- 决定：暂不纳入真实主执行链路
- 原因：未稳定实现，优先保证主路径可运行

### 4. 测试策略
- 决定：集成测试优先关闭不稳定外部依赖（如 AI / PoA）
- 原因：先验证 orchestrator 主链路与多网络能力，再逐步恢复外部能力

### 5. 报告 schema
- 决定：统一保留并兼容以下字段
  - `address`
  - `network`
  - `timestamp`
  - `scan_time`
  - `risk_score`
  - `risk_level`
  - `total_findings`
  - `findings`
  - `severity_breakdown`
  - `summary`
  - `contract_name`
  - `capability_coverage`
  - `degraded_flags`
- 原因：同时兼容 orchestrator 输出、旧 DB 存储、dashboard 展示

### 6. 数据库存储兼容
- 决定：`db.save_scan()` 接受回退映射
  - `summary <- severity_breakdown`
  - `scan_time <- timestamp`
  - `contract_name <- name`
- 原因：降低重构期 schema 断裂风险

### 7. dashboard 优先级
- 决定：先做低风险兼容，不做大规模 UI 重写
- 原因：P0 是主扫描链路纯化，不让 UI 工作抢占核心架构改造

### 8. 上下文治理
- 决定：频繁压缩的核心解法是工作记忆外置化，而不是继续堆上下文
- 落地：新增
  - `STATE.md`
  - `TASKS_ACTIVE.md`
  - `DECISIONS.md`
- 原因：减少每轮重复汇报、降低上下文膨胀
