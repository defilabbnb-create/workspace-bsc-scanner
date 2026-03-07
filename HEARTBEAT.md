# HEARTBEAT.md

当前常规心跳无需主动打扰。

如需后台巡检，只执行以下安全项：
1. `python3 scripts/project_ops_check.py`
2. 若返回 `OPS_TOOLING_FAIL`，再汇报失败项
3. 若全部通过，保持安静
