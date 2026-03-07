# STATE.md

## 当前主线
P0 主线：BSC Scanner 报告 schema 与主显示链路收敛：
`scanner -> save_scan -> observed_contracts.metadata.latest_scan -> dashboard`

## 当前状态
- 已完成 `latest_scan` 主显示契约收敛，dashboard 主显示不再依赖 `scans.report_json` 回退
- 已完成 `contract_name / capability_coverage / degraded_flags / priority_reason / summary / scan_time` 的 scanner -> db -> dashboard 对齐
- 已补充边界文档：`docs/SCAN_SCHEMA_BOUNDARY.md`、`docs/SCHEMA_TECH_DEBT.md`
- 已把 `docs/CODEBASE_CLEANUP_CANDIDATES.md` 从候选清单推进为执行级 cleanup guide
- 已完成入口边界澄清：`main.py` 主链 CLI、`scan.py` 兼容 CLI、`start_shadow_scanner.py` 近失效 shadow residue
- 已完成 root test cleanup 分层：shadow / redteam / demo_experimental / analysis / poa / integration_like
- 待推进：仅在文档边界稳定后，选择最安全 bucket 做真实隔离/迁移

## 当前 blocker
- 仓库噪音极大，存在大量 untracked / 历史实验文件，必须精准提交
- `integration_like` 不是同质桶：`test_e2e_simplified.py` 为 tracked，`test_production_upgrade.py` 为 untracked，不能批量处理
- `start_shadow_scanner.py` 子链实现缺失，不适合作为健康运行链看待

## 下一步
1. 保持 docs-first，继续只动 cleanup / continuity 文档
2. 优先围绕 `demo / experimental` 与 `analysis / poa / integration_like` 做执行顺序细化
3. 单独审 tracked 的 `test_e2e_simplified.py`，不要与 untracked 候选混批
4. 每次仅验证本轮相关文档与最小自检

## 本轮只应关注文件
- `docs/CODEBASE_CLEANUP_CANDIDATES.md`
- `STATE.md`
- `TASKS_ACTIVE.md`
- `DECISIONS.md`
