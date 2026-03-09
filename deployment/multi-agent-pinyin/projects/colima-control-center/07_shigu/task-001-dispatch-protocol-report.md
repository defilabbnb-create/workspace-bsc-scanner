# Task-001 追加报告 - chanpin / dispatch protocol

## 结论
已把 `chanpin` 的任务派发机制升级为：
- 二阶段确认（dispatch -> accept）
- 事件流驱动（task_events.jsonl）
- watchdog 自动追踪（ACK / idle / stalled）

## 新增文件
- `06_jueding/dispatch_queue.json`
- `06_jueding/acceptance_receipts.json`
- `06_jueding/task_events.jsonl`
- `06_jueding/dispatch_protocol.md`

## 升级文件
- `06_jueding/task_state.json`
- `06_jueding/dispatch_runtime.json`
- `06_jueding/progress_summary.py`
- `07_shigu/watchdog_report.md`

## 新状态机
- planned
- dispatched
- accepted
- running
- accepted_but_idle
- dispatch_timeout
- stalled
- blocked
- done
- verified

## 价值
- 解决“已计划 != 已派发”
- 解决“已派发 != 已接单”
- 解决“已接单 != 已开工”
- 让 `chanpin` 后续可以精确回答：他们到底接了没有、跑了没有、卡了没有
