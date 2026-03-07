# TASKS_ACTIVE.md

## doing
- [ ] 继续以 docs-first 方式收敛 `docs/CODEBASE_CLEANUP_CANDIDATES.md`
- [ ] 为 `demo / experimental` 生成真实迁移/忽略方案
- [ ] 单独审 `test_e2e_simplified.py`（tracked），确认其主线归属
- [ ] 每轮 cleanup 后继续运行 self-check + focus-audit
- [ ] 控制回复长度，避免重复汇报导致上下文膨胀

## done
- [x] `latest_scan` 主显示边界收敛到 `scanner -> save_scan -> observed_contracts.metadata.latest_scan -> dashboard`
- [x] `contract_name / capability_coverage / degraded_flags / priority_reason / summary / scan_time` 已在 scanner / db / dashboard 对齐
- [x] `docs/SCAN_SCHEMA_BOUNDARY.md` 与 `docs/SCHEMA_TECH_DEBT.md` 已建立
- [x] `docs/CODEBASE_CLEANUP_CANDIDATES.md` 已升级为 execution-grade cleanup guide
- [x] 已明确 CLI 边界：`main.py` 主链 CLI、`scan.py` 兼容 CLI、`start_shadow_scanner.py` shadow residue
- [x] 已完成 root test cleanup 分层：shadow / redteam / demo_experimental / analysis / poa / integration_like
- [x] 已确认 `demo / experimental`、`analysis`、`poa` 多数为 untracked cleanup 候选
- [x] 已确认 `integration_like` 为 tracked/untracked 混合子类，不能批处理
- [x] `./venv/bin/python scripts/project_self_check.py` 持续通过（含 integration 5/5）

## dropped
- [x] 在本阶段直接做 runtime/shadow 文件迁移（先不做）
- [x] 把 `integration_like` 当成同质桶批量清理（已否决）

## rules
- 只提交本轮相关文件
- 不被全仓库脏状态带偏
- 优先文档与边界澄清，不抢跑真实大规模迁移
- tracked 与 untracked 候选必须分开处理
