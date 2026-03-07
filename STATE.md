# STATE.md

## 当前主线
P0 主线：BSC Scanner 报告 schema 与主显示链路收敛：
`scanner -> save_scan -> observed_contracts.metadata.latest_scan -> dashboard`

## 当前状态
- 已完成 `latest_scan` 主显示契约收敛，dashboard 主显示不再依赖 `scans.report_json` 回退
- 已完成 `contract_name / capability_coverage / degraded_flags / priority_reason / summary / scan_time` 的 scanner -> db -> dashboard 对齐
- 已补充边界文档：`docs/SCAN_SCHEMA_BOUNDARY.md`、`docs/SCHEMA_TECH_DEBT.md`
- 已把 `docs/CODEBASE_CLEANUP_CANDIDATES.md` 从候选清单推进为执行级 cleanup guide，并进一步收口为可执行迁移手册：
  - one-page execution map
  - wave1 / wave2 / wave3 command drafts
  - unified preflight checklist
  - final execution checklist
- 已完成入口边界澄清：`main.py` 主链 CLI、`scan.py` 兼容 CLI、`start_shadow_scanner.py` 近失效 shadow residue
- 已完成 root test cleanup 分层：shadow / redteam / demo_experimental / analysis / poa / integration_like
- 当前 docs-first cleanup 阶段已闭环；下一默认动作是按 checklist 选择性进入 `wave1 / test_mlx_performance.py` 的真实迁移演练

## 当前 blocker
- 仓库噪音极大，存在大量 untracked / 历史实验文件，必须精准提交
- `integration_like` 不是同质桶：`test_e2e_simplified.py` 为 tracked，`test_production_upgrade.py` 为 untracked，不能批量处理
- `start_shadow_scanner.py` 子链实现缺失，不适合作为健康运行链看待
- 真实迁移尚未开始；必须保持 docs 提交与真实文件迁移提交分离

## 下一步
1. 如继续执行，优先只演练 `wave1 / test_mlx_performance.py`
2. `wave2` 仅在 `wave1` clean 收口后启动
3. tracked 的 `test_e2e_simplified.py` 继续走独立审查流，不与 untracked 候选混批
4. 每次仅验证当前 wave 相关文件与最小自检

## 本轮只应关注文件
- `docs/CODEBASE_CLEANUP_CANDIDATES.md`
- `STATE.md`
- `TASKS_ACTIVE.md`
- `DECISIONS.md`
- `memory/2026-03-07.md`
