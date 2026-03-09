# Dispatch Protocol - Colima Control Center

## 目标
把任务派发升级成 **二阶段确认 + 事件流驱动 + watchdog 自动追踪** 的协议系统。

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

## 标准状态
- `planned`
- `dispatched`
- `accepted`
- `running`
- `accepted_but_idle`
- `dispatch_timeout`
- `stalled`
- `blocked`
- `done`
- `verified`

## watchdog 规则
- 30 秒无 ACK -> `dispatch_timeout`
- 60 秒有 ACK 但无 running 迹象 -> `accepted_but_idle`
- 15 分钟无新事件 -> `stalled`
- `done` 后等待主线验收 -> `verified`

## 对外汇报口径
1. 已计划
2. 已派发，待接单
3. 已接单，执行中
4. 已完成，待验收

## 当前落地文件
- `06_jueding/dispatch_queue.json`
- `06_jueding/acceptance_receipts.json`
- `06_jueding/task_events.jsonl`
- `06_jueding/task_state.json`
- `06_jueding/dispatch_runtime.json`
- `06_jueding/progress_summary.py`
- `07_shigu/watchdog_report.md`
