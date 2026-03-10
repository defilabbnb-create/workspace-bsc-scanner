# Task-001 追加报告 - protocol write safety

## 结论
本轮补了协议文件写入安全层，解决执行单元在写 `task_state.json` / `dispatch_runtime.json` / `acceptance_receipts.json` / `task_events.jsonl` 时容易因工具参数格式错误而自毁的问题。

## 新增文件
- `06_jueding/protocol_safe_writer.py`

## 新增规则
- 协议文件更新优先统一走 `protocol_safe_writer.py`
- `write.content` 必须是字符串，不允许直接传对象
- 工具参数校验失败必须单独定性为：
  - `tool_validation_failure`
  - `protocol_write_failure`

## 价值
- 避免 `task-008C` 这类“内容没错，但写协议时工具用错导致整个执行线崩掉”
- 让 `chanpin` 能区分：
  - 业务失败
  - 执行链失败
  - 工具层失败

## 当前判断
这层补上后，协议系统更接近真正可复用的编排底座，而不是容易被单个 worker 工具误用拖垮的脆弱链路。
