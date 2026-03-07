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
- 决定：前端阶段先修崩溃与字段链路，再做高收益暗黑 UI 精修，不做脱离主链的数据层重写
- 原因：用户已明确反馈前端“很乱/很丑/很多报错”，需要先恢复可用性与主视觉层级，同时保持 `latest_scan` 主显示链路稳定

### 8. 上下文治理
- 决定：频繁压缩的核心解法是工作记忆外置化，而不是继续堆上下文
- 落地：新增
  - `STATE.md`
  - `TASKS_ACTIVE.md`
  - `DECISIONS.md`
- 原因：减少每轮重复汇报、降低上下文膨胀

### 9. 主显示边界
- 决定：`observed_contracts.metadata.latest_scan` 是 dashboard / lifecycle 的主显示契约；`scans.report_json` 仅保留 archive / compatibility 角色
- 原因：让 scanner -> save_scan -> dashboard 显示链路稳定收敛，避免 fallback 漂移

### 10. cleanup 执行策略
- 决定：当前阶段保持 docs-first，只推进 cleanup 文档与边界澄清，不直接做大规模文件迁移
- 原因：仓库脏状态重，先把 stale / compat / untracked / tracked 边界写清，再做真实隔离更安全

### 11. CLI 边界
- 决定：`main.py` 视为主链聚合 CLI；`scan.py` 视为兼容式轻量 CLI；`start_shadow_scanner.py` 视为近失效 shadow residue
- 原因：三者不应被同一 cleanup 策略处理，主链与 shadow 残留必须分离

### 12. root test cleanup 分层
- 决定：`P2B` 拆分为 `shadow` / `redteam` / `demo_experimental` / `analysis` / `poa` / `integration_like`
- 原因：先按风险与主线关联度分层，再决定迁移/忽略/保留策略

### 13. tracked 与 untracked 分治
- 决定：对 root test cleanup 候选，tracked 与 untracked 不能混批处理
- 现状：`demo_experimental`、`analysis`、`poa` 当前主要是 untracked；`integration_like` 中 `test_e2e_simplified.py` 为 tracked，而 `test_production_upgrade.py` 为 untracked
- 原因：避免误把仍可能属于主线资产的 tracked 文件按实验残留清掉

### 14. docs-first cleanup 阶段闭环
- 决定：当 `docs/CODEBASE_CLEANUP_CANDIDATES.md` 已具备 one-page execution map、wave1/2/3 command drafts、unified preflight checklist、final execution checklist 后，视为 docs-first cleanup 阶段完成
- 原因：到这一点，文档已从候选说明升级为可直接执行的迁移手册，继续扩写收益明显下降

### 15. 真实迁移 gate
- 决定：真实迁移必须从 `wave1 / test_mlx_performance.py` 开始，并严格按 final execution checklist 执行；docs 提交与真实文件迁移提交不得混在同一执行提交里
- 原因：在脏仓库中，先拿最安全的 untracked 单文件样板验证流程，能把 staging 污染、目录漂移、回退成本都压到最低

### 16. docs-first 已转入真实执行阶段
- 决定：当 `wave1 / wave2a / wave2b / wave3` 以及后续 analysis / poa / kb-evolution / manual-demo 低风险 residue 均已完成隔离提交后，当前 cleanup 阶段不再是“是否开始执行”，而是“何时停止继续推进尾部高耦合项”
- 原因：低风险收益已经兑现，剩余对象的风险结构发生了变化

### 17. 剩余 root residue 视为尾部高耦合区
- 决定：当前剩余 root 文件 `test_attack_demo.py`、`test_e2e_redteam.py`、`test_e2e_simplified.py`、`test_enhanced_monitor.py`、`test_production_upgrade.py`、`test_proxy_analysis.py`、`test_shadow_system.py`、`test_visual_evolution.py` 不再默认进入执行流，必须先二次分层再决策
- 原因：这些对象更接近 redteam / runtime / shadow / tracked integration / side-effect 区，继续直接迁移的风险明显高于前一批

### 18. OpenClaw transcript 异常与 repo cleanup 分离判断
- 决定：`c88d1e6f-ae6f-4c02-a88b-9c2849b77ad5.jsonl` 的 repeated repair 归因为 OpenClaw 会话写入截断问题，而非本轮 repo cleanup 引入的主链回归
- 现状：重启 gateway 后，日志未再出现新的 `session file repaired`，当前视为暂时恢复
- 原因：主链自检持续 PASS，repair 证据集中在主会话 transcript JSONL 的 user message 截断写入

### 19. 尾部处理策略改为“审查先于迁移”
- 决定：当 5 并行尾部审查确认 shadow / runtime / redteam / tracked-hold 四路都不存在新的安全立即迁移对象后，后续默认动作改为先写回审查结论，不再继续从 root residue 中抽取下一个 move 目标
- 原因：尾部对象已不是低成本 residue，而是高耦合/缺实现/side-effect 邻近对象，继续 move 的收益风险比已经转差

### 20. 前端修复采用“单写入收敛”
- 决定：前端阶段允许并行只读审查，但真实实现只通过单写入通道收敛到 `src/dashboard_enhanced.py`、`src/dashboard.py`、`src/db.py`
- 原因：避免在脏仓库中同时展开多条 UI 改动支线，降低 staging 污染与字段链路回归风险
