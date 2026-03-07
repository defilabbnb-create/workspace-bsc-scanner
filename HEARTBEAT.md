# HEARTBEAT.md

当前常规心跳无需主动打扰。

如需后台巡检，只执行以下安全项：
1. `python3 scripts/project_ops_check.py --quiet`
2. 若返回 `OPS_TOOLING_FAIL`，再汇报失败项
3. 若全部通过，保持安静

可选的夜间维护由：
- `scripts/run_nightly_maintenance.sh`
- `scripts/install_ops_cron.sh` 生成 cron 模板
