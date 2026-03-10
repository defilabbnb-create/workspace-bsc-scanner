# Dispatch Protocol - Colima Control Center

## 目标
把任务派发升级成 **二阶段确认 + 事件流驱动 + watchdog 自动追踪 + 验收失败回流** 的协议系统。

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

## 协议文件写入安全规则
### 禁止直接把对象传给 `write.content`
协议文件是 JSON / JSONL，但工具层 `write.content` 只能接收字符串。

因此执行单元必须：
- 先序列化 JSON 为字符串
- 或统一调用 `06_jueding/protocol_safe_writer.py`

禁止：
- 直接传 `content: { ... }`

### 新异常分类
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

### 原因
`run` 模式是一次性执行，子代理如果把 ACK 当成最终交付，会导致：
- 看似已接单
- 实际未执行主任务
- 状态机被误导

### 修正策略
1. ACK 只代表接单，不代表开工完成
2. 若 `run` 模式只回 ACK 即退出，直接记为 `invalid_completion`
3. 这类任务后续必须：
   - 改成 `persistent_session_worker` 模式重派
   - 或者由 dispatcher 分两次投递（先接单，再提交执行命令）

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
- 60 秒有 ACK 但无 running 迹象 -> `accepted_but_idle`
- 15 分钟无新事件 -> `stalled`
- ACK 后立即结束且无主任务产出 -> `invalid_completion`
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
- 收敛进度
- 接收缺陷
- 决定回流对象
- 关闭任务（verified gate）

### `houduan`
- 负责 probe / api / cache / degrade / schema consistency
- 不裁定测试是否通过

### `qianduan`
- 负责 UI 状态表达 / 交互反馈 / 空态错误态 / 日志抽屉
- 不擅自发明后端字段

### `ceshi`
- 负责验收
- 负责缺陷分诊
- 负责给出 owner 建议与阻断等级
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

## verified 闸门
只有同时满足以下条件，任务才能进入 `verified`：
- 有有效 commit hash
- 有最小验证结果
- `ceshi` 验收通过
- 无 blocker
- 若涉及接口契约，`status_schema.md` 已同步

## 当前落地文件
- `06_jueding/dispatch_queue.json`
- `06_jueding/acceptance_receipts.json`
- `06_jueding/task_events.jsonl`
- `06_jueding/task_state.json`
- `06_jueding/dispatch_runtime.json`
- `06_jueding/progress_summary.py`
- `06_jueding/protocol_safe_writer.py`
- `06_jueding/team_playbook.md`
- `06_jueding/searxng-setup.md`
- `07_shigu/watchdog_report.md`
