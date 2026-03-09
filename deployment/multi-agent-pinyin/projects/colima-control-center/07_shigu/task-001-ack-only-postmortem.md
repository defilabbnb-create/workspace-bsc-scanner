# Task-001 追加报告 - chanpin / ACK-only 问题复盘

## 结论
刚刚遇到的核心问题不是“未接单”，而是：
- 已接单
- 但执行单元在 `run` 模式下只返回 ACK 就结束
- 没有继续执行主任务

这属于典型的 `ACK-only completion`，必须判定为协议异常，而不是正常完成。

## 根因
1. 当前子任务使用 `mode=run`
2. prompt 虽要求“先 ACK 再继续执行”，但执行单元把 ACK 当成最终回答
3. 状态机原先缺少 `invalid_completion`，导致这类异常不够显式
4. watchdog 原先只盯 ACK / idle / stalled，没有单独识别“ACK 后立即结束”
5. `progress_summary.py` 还存在时区混用问题，影响自动判断稳定性

## 修复
- 新增状态：`invalid_completion`
- 在 `dispatch_protocol.md` 明确：ACK 不是完成
- 在 `task_state.json / dispatch_queue.json / dispatch_runtime.json / task_events.jsonl` 中把 `task-006B / task-008A` 标记为 `invalid_completion`
- 在 `dispatch_queue.json` 中增加 `execution_mode=persistent_session_worker`
- 在 `progress_summary.py` 中修复：
  - offset-naive / offset-aware 时间比较问题
  - 增加 `invalid_completion` 检测与展示

## 新策略
后续这类任务不再用单次 `run + ACK` 作为完整执行闭环。
应改成：
- 持久 worker session
- 或 dispatcher 两次投递
- ACK 之后必须继续收到 running / done / commit 证据

## 当前判断
- `task-006B`: invalid_completion
- `task-008A`: invalid_completion
- 需要按新策略重派
