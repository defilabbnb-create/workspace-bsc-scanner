# Dispatch Protocol - Colima Control Center

## 目标
把任务派发升级成 **二阶段确认 + 事件流驱动 + watchdog 自动追踪 + 验收失败回流 + 交付闸门治理** 的协议系统。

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
- 写入 `acceptance_receipts.json`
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

### 分类说明
- `business_logic_failure`：业务逻辑、接口行为或页面功能本身错误
- `contract_mismatch`：前后端 schema / 字段 / 状态约定不一致
- `execution_chain_failure`：任务链断裂、ACK-only、卡死、无交付包、无 running proof
- `protocol_tooling_failure`：协议写入、工具参数、运行器格式错误、状态机驱动层故障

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
