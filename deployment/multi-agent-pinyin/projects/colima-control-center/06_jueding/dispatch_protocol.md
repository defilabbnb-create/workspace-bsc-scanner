# Dispatch Protocol - Colima Control Center

## 目标
把任务派发升级成 **二阶段确认 + 事件流驱动 + watchdog 自动追踪 + 验收失败回流 + 交付闸门治理 + control-plane 自动收口** 的协议系统。

## 核心架构：Control Plane vs Data Plane
### Data Plane（执行面）
`houduan / qianduan / ceshi` 属于 Data Plane，只负责：
- 执行任务
- 产出代码 / 文档 / 测试报告
- 向 `task_events.jsonl` 追加事实事件

### Control Plane（控制面）
`chanpin / autopilot` 属于 Control Plane，独占负责：
- `task_state.json`
- `dispatch_queue.json`
- `dispatch_runtime.json`
- `acceptance_receipts.json`
- `watchdog_report.md`

### 绝对读写隔离
- Data Plane **只允许 append** `task_events.jsonl`
- Data Plane **禁止直接写** 全局状态 / 队列 / watchdog 文件
- Control Plane 是唯一可以做状态跃迁、队列清理、报告重建的执行者

## 单一真相源
- `task_events.jsonl` 是唯一事实源（source of truth）
- `task_state.json`、`dispatch_queue.json`、`dispatch_runtime.json`、`acceptance_receipts.json`、`watchdog_report.md` 全部由 Control Plane 从事件流派生
- 任何“事件已 pass，但状态仍 waiting”的情况，一律视为 `chanpin/autopilot control-plane failure`

## 两阶段协议
### Phase 1: dispatch
`chanpin` / `dispatcher` 发出任务后，先写：
- `dispatch_queue.json`
- `dispatch_runtime.json`
- `task_events.jsonl`

任务状态此时只能是：
- `dispatched`

### Phase 2: accept
执行单元第一条回复必须是 ACK 回执，至少包含：
```json
{
  "task_id": "task-006B",
  "ack": true,
  "status": "accepted",
  "owner_scope": ["02_houduan/control_api.py"],
  "eta_minutes": 8,
  "risk": "medium"
}
```

收到 ACK 后：
- 由 Control Plane 写入 `acceptance_receipts.json`
- 追加 `task_events.jsonl`
- 更新 `task_state.json`

## Task Pack 硬要求
`chanpin` 派工时，必须附最小任务包：
```json
{
  "task_id": "task-008B",
  "goal": "完成浏览器级联调验收",
  "in_scope": ["04_ceshi/test-report.md", "07_shigu/task-008-ceshi-report.md"],
  "out_of_scope": ["02_houduan/*.py", "03_qianduan/index.html"],
  "owner_scope": ["04_ceshi/test-report.md"],
  "input_files": ["04_ceshi/test-plan.md", "02_houduan/status_schema.md"],
  "required_outputs": ["04_ceshi/test-report.md", "07_shigu/task-008-ceshi-report.md"],
  "validation_minimum": ["browser smoke", "api contract check"],
  "handoff_to": "chanpin",
  "failure_route": "defects.json -> repair task -> ready_for_retest"
}
```

没有任务包，不应进入正式派发。

## Running Proof 硬要求
### ACK 之后必须补 `running_proof`
执行单元进入 running 后，必须尽快补一条开工证据，至少包含：
```json
{
  "task_id": "task-008B",
  "event": "running_proof",
  "changed_files": ["04_ceshi/test-report.md"],
  "validation_plan": ["open browser", "check /api/status/overview"],
  "blockers": []
}
```

### 价值
- 防止假 running
- 防止 ACK 后空转
- 让 `chanpin` 更早发现跑偏 / 越界 / blocker

## Delivery Package 硬要求
### 没有交付包，不算 `done`
执行角色要进入 `done`，必须先提交完整 delivery package，至少包含：
```json
{
  "changed_files": ["04_ceshi/test-report.md"],
  "validation_commands": ["python3 -m py_compile ..."],
  "validation_result": "pass",
  "commit_hash": "abc12345",
  "remaining_risks": ["acceptance 波动待复验"],
  "retest_required": true
}
```

### 判定规则
缺少以下任一项，不允许进入 `done`：
- `changed_files`
- `validation_commands`
- `validation_result`
- `commit_hash`（文档/协议任务也要有 commit）
- `remaining_risks`
- `retest_required`

## 验收门禁（Verified Gate）
### `task_complete(pass)` 不是最终结论
`ceshi` 汇报 `task_complete(pass)` 后，必须先由 Control Plane 执行 Verified Gate：
- delivery package 完整
- `validation_result = pass`
- `commit_hash` 存在
- `blocker != true`
- 验证报告存在且与事件一致
- 未越权修改 owner scope 之外文件

### Gate 失败后的动作
若 Gate 不通过：
- 不允许进入 `verified`
- Control Plane 必须回写：
  - `failed_in_verification`
  - 或 `gate_evaluation_failed`
- 然后创建 repair task / ready_for_retest 链路

## 原子化状态抹平（Atomic Reconcile）
### 通过 Gate 后必须一次性完成
Control Plane 必须在同一轮 reconcile 中完成：
1. `task_state.json` -> 当前任务跃迁为 `verified`
2. `dispatch_queue.json` -> 从 queue 中移除当前任务
3. `dispatch_runtime.json` -> 从 `active_runs` 剔除，归档到 `completed_runs`
4. `acceptance_receipts.json` -> 更新 receipt 为 `verified`
5. `task_events.jsonl` -> 追加 `state_reconciled` 事件
6. `watchdog_report.md` -> 重新生成

### 禁止半成品状态
不允许出现：
- queue 已删但 task_state 未更新
- task_state 已 verified 但 runtime 仍在 active_runs
- receipt 仍停在 accepted

任何中间态失败都要定性为：
- `control_plane_write_failure`
- 或 `reconcile_missed`

## 协议文件写入安全规则
### 禁止直接把对象传给 `write.content`
协议文件是 JSON / JSONL，但工具层 `write.content` 只能接收字符串。

因此执行单元必须：
- 先序列化 JSON 为字符串
- 或统一调用 `06_jueding/protocol_safe_writer.py`

禁止：
- 直接传 `content: { ... }`

## 新异常分类
若执行单元在协议文件写入阶段因工具格式错误导致失败，必须判定为：
- `protocol_write_failure`
- 或 `tool_validation_failure`

这类异常属于：
- 执行链路失败
- 不属于业务功能失败

## 关键补充：ACK 不是完成
### 禁止 ACK-only completion
如果执行单元在 `mode=run` 下：
- 只返回 ACK
- 没有继续编辑 / 验证 / 提交
- 任务直接结束

则必须判定为：
- `invalid_completion`

不能判定为：
- `done`
- `verified`
- 正常完成

## 缺陷分类（Defect Taxonomy）
所有失败必须落入以下四类之一：
- `business_logic_failure`
- `contract_mismatch`
- `execution_chain_failure`
- `protocol_tooling_failure`

### 新增控制面故障分类
- `stale_state_detected`
- `reconcile_missed`
- `gate_evaluation_failed`
- `control_plane_write_failure`
- `autopilot_dispatch_failure`

### 分类说明
- `business_logic_failure`：业务逻辑、接口行为或页面功能本身错误
- `contract_mismatch`：前后端 schema / 字段 / 状态约定不一致
- `execution_chain_failure`：任务链断裂、ACK-only、卡死、无交付包、无 running proof
- `protocol_tooling_failure`：协议写入、工具参数、运行器格式错误、状态机驱动层故障
- `stale_state_detected`：事件流已变更，但控制面状态未跟进
- `reconcile_missed`：Control Plane 未执行或未完成状态收口
- `gate_evaluation_failed`：Gate 校验缺失或交付包不完整
- `control_plane_write_failure`：Control Plane 在写状态 / queue / runtime / report 时失败
- `autopilot_dispatch_failure`：自动推进下一轮任务失败

## 标准状态
- `planned`
- `dispatched`
- `accepted`
- `running`
- `accepted_but_idle`
- `dispatch_timeout`
- `stalled`
- `invalid_completion`
- `protocol_write_failure`
- `tool_validation_failure`
- `blocked`
- `done`
- `failed_in_verification`
- `needs_redispatch`
- `ready_for_retest`
- `verified`

## watchdog 规则
- 30 秒无 ACK -> `dispatch_timeout`
- 60 秒有 ACK 但无 `running_proof` / running 迹象 -> `accepted_but_idle`
- 15 分钟无新事件 -> `stalled`
- ACK 后立即结束且无主任务产出 -> `invalid_completion`
- 有 running 但无 delivery package -> 不允许 `done`
- 协议文件写入失败 -> `protocol_write_failure`
- 工具参数校验失败 -> `tool_validation_failure`
- `done` 后等待 `ceshi` 验收 -> `ready_for_retest`
- `ceshi` 验收失败 -> `failed_in_verification`
- `chanpin` 创建 repair task -> `needs_redispatch`
- 修复完成并复验通过 -> `verified`
- 事件流已 pass 但状态仍 waiting -> `stale_state_detected`

## 验收失败回流协议
### `ceshi` 失败时必须输出结构化缺陷
缺陷至少包含：
```json
{
  "defect_id": "defect-008B-001",
  "source_task": "task-008B",
  "failure_type": "contract_mismatch",
  "severity": "P1",
  "owner_role": "houduan",
  "summary": "acceptance 接口在 omxl 失败时返回结构不稳定",
  "repro_steps": ["打开 dashboard", "触发 acceptance"],
  "expected": "返回稳定 error envelope",
  "actual": "前端收到不一致字段",
  "blocking": true,
  "recommended_redispatch": "task-006C"
}
```

### `chanpin` 收到失败报告后的动作
1. 把原任务标记为 `failed_in_verification`
2. 生成缺陷条目并写入 defects 文件
3. 创建 repair task（如 `task-006C` / `task-007C`）
4. 把 repair task 标记为 `needs_redispatch`
5. 修复完成后把原测试任务标为 `ready_for_retest`
6. 再次派给 `ceshi` 复验

## 自主化推进（Autonomous Dispatch）
Control Plane 完成 verified 收口后，不允许停在 idle：
1. 先做主链缺口判断（是否仍有 blocker / retest / repair task）
2. 再做 Project Review / Visual Gap Review
3. 若发现缺口，自动生成下一轮 dispatch plan
4. 自动把下一轮任务塞入 `dispatch_queue.json`

## SearXNG 集成原则
- 本地事实源优先于外部搜索
- 搜索只用于增强方案，不直接覆盖项目约束
- 关键结论必须回写协议、playbook、测试文档
- 关键架构结论至少要有 2 个独立高质量来源支撑

### 搜索模版
- `chanpin`: `multi-agent orchestration watchdog retry dead letter queue release gate defect triage best practices`
- `houduan`: `FastAPI control API error envelope retry degrade background task subprocess best practices`
- `qianduan`: `operations dashboard alerts empty error loading drawer action feedback UX best practices`
- `ceshi`: `test plan checklist defect triage release gate blocker severity template operations dashboard`

## 角色职责
### `chanpin`
- 拆任务
- 控边界
- 派工
- 审任务包质量
- 审 delivery package 完整度
- 接收缺陷
- 决定回流对象
- 执行 verified gate
- 执行 atomic reconcile
- 触发 watchdog 重建
- 自动推进下一轮任务

### `houduan`
- 负责 probe / api / cache / degrade / schema consistency
- 必须保证接口可诊断、可降级、可审计
- 不裁定测试是否通过
- 不负责全局协议状态收口

### `qianduan`
- 负责 UI 状态表达 / 交互反馈 / 空态错误态 / 日志抽屉
- 必须保证动作可反馈、状态可见、契约不漂移
- 不擅自发明后端字段
- 不负责全局协议状态收口

### `ceshi`
- 负责验收
- 负责缺陷分诊
- 负责给出 owner 建议与阻断等级
- 必须判断 blocker / non-blocker
- 只负责汇报事实与证据
- 不直接越权修代码
- 不直接收口全局协议状态

## 对外交付模板
执行角色最终报告必须包含：
1. 改了什么
2. 改了哪些文件
3. 验证命令
4. 验证结果
5. commit hash
6. 剩余风险
7. 是否需要 `ceshi` 复验
8. delivery package 是否完整

## verified 闸门
只有同时满足以下条件，任务才能进入 `verified`：
- 有有效 commit hash
- 有最小验证结果
- 有 delivery package
- `ceshi` 验收通过
- 无 blocker
- 若涉及接口契约，`status_schema.md` 已同步
- 通过 `release_gate.md` 的评分线
- 由 Control Plane 完成 reconcile 与 report regeneration
- 关闭任务（verified gate）

### `houduan`
- 负责 probe / api / cache / degrade / schema consistency
- 必须保证接口可诊断、可降级、可审计
- 不裁定测试是否通过

### `qianduan`
- 负责 UI 状态表达 / 交互反馈 / 空态错误态 / 日志抽屉
- 必须保证动作可反馈、状态可见、契约不漂移
- 不擅自发明后端字段

### `ceshi`
- 负责验收
- 负责缺陷分诊
- 负责给出 owner 建议与阻断等级
- 必须判断 blocker / non-blocker
- 不直接越权修代码

## 对外交付模板
执行角色最终报告必须包含：
1. 改了什么
2. 改了哪些文件
3. 验证命令
4. 验证结果
5. commit hash
6. 剩余风险
7. 是否需要 `ceshi` 复验
8. delivery package 是否完整

## verified 闸门
只有同时满足以下条件，任务才能进入 `verified`：
- 有有效 commit hash
- 有最小验证结果
- 有 delivery package
- `ceshi` 验收通过
- 无 blocker
- 若涉及接口契约，`status_schema.md` 已同步
- 通过 `release_gate.md` 的评分线

## 当前落地文件
- `06_jueding/dispatch_queue.json`
- `06_jueding/acceptance_receipts.json`
- `06_jueding/task_events.jsonl`
- `06_jueding/task_state.json`
- `06_jueding/dispatch_runtime.json`
- `06_jueding/progress_summary.py`
- `06_jueding/protocol_safe_writer.py`
- `06_jueding/team_playbook.md`
- `06_jueding/release_gate.md`
- `06_jueding/patterns-and-anti-patterns.md`
- `06_jueding/searxng-setup.md`
- `07_shigu/watchdog_report.md`
