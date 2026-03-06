# TASKS_ACTIVE.md

## doing
- [ ] 精准提交本轮闭环增强改动（slither 探测 + self-check 联动 focus-audit）
- [ ] 每轮优化后自动运行 self-check + focus-audit
- [ ] 继续核对 dashboard / db 统计口径是否完全统一
- [ ] 控制回复长度，避免重复回报导致上下文膨胀

## done
- [x] `Scanner` 主路径接入 `MasterOrchestrator`
- [x] `PlanningAgent` 热路径缓存优化
- [x] capability_coverage / degraded_flags 从 planning 贯通到 synthesis
- [x] `summary` 在 synthesis/scanner 层完成兼容
- [x] `db.save_scan()` 兼容 `severity_breakdown -> summary`
- [x] `dashboard_enhanced.py` 兼容 capability / degraded 信息展示
- [x] `./venv/bin/python tests/test_integration.py` 通过（5/5）

## dropped
- [x] 等待后台漂移 session 继续产出（已放弃）
- [x] 依赖无效并行 worktree 继续推进 P0（已改为本地直接接管）

## rules
- 只提交本轮相关文件
- 不被全仓库脏状态带偏
- 优先主链路，不让 dashboard 深拆抢占 P0
