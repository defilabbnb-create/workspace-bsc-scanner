# STATE.md

## 当前主线
P0 主线：BSC Scanner 报告 schema 与主显示链路收敛：
`scanner -> save_scan -> observed_contracts.metadata.latest_scan -> dashboard`

## 当前状态
- 已完成 `latest_scan` 主显示契约收敛，dashboard 主显示不再依赖 `scans.report_json` 回退
- 已完成 `contract_name / capability_coverage / degraded_flags / priority_reason / summary / scan_time` 的 scanner -> db -> dashboard 对齐
- 已补充边界文档：`docs/SCAN_SCHEMA_BOUNDARY.md`、`docs/SCHEMA_TECH_DEBT.md`
- cleanup 已从 docs-first blueprint 进入真实执行，并完成一批低风险 residue 迁移：
  - `scripts/benchmarks/mlx/test_mlx_performance.py`
  - `legacy/experiments/assistant_automation/test_automation.py`
  - `legacy/experiments/assistant_automation/test_full_automation.py`
  - `legacy/redteam/test_dapp_attack_demo.py`
  - `legacy/analysis/dapp/test_dapp_system.py`
  - `test/poa/test_poa_generator.py`
  - `test/poa/test_poa_integration.py`
  - `legacy/analysis/dapp/test_enhanced_analyzer.py`
  - `legacy/analysis/kb_evolution/test_hybrid_kb.py`
  - `legacy/analysis/kb_evolution/test_kb_v2.py`
  - `test/manual_demos/scanner/test_high_risk_demo.py`
- 已完成 5 并行尾部审查，确认剩余对象没有新的安全立即迁移入口
- 当前剩余 root residue 已进入尾部高耦合区：`test_attack_demo.py`、`test_e2e_redteam.py`、`test_e2e_simplified.py`、`test_enhanced_monitor.py`、`test_production_upgrade.py`、`test_proxy_analysis.py`、`test_shadow_system.py`、`test_visual_evolution.py`，以及 shadow 配对项 `start_shadow_scanner.py`
- OpenClaw transcript repair 目前未见 `2026-03-07T13:44:26.670Z` 之后的新 repair 记录
- 前端修复已进入第二轮单写入精修：在 `df255bf` 基础上继续压缩信息噪音、统一指标卡/expander 层级、优化暗黑视觉密度，不改动主链字段契约

## 当前 blocker
- 仓库噪音极大，存在大量 untracked / 历史实验文件，必须精准提交
- 剩余 root residue 大多更接近 redteam / runtime monitoring / shadow / tracked integration，继续直接迁移风险明显上升
- `test_e2e_simplified.py` 为 tracked，仍应保持独立审查流
- `test_visual_evolution.py` 仍触达 telegram/async side-effect 邻近区，不宜并入当前安全迁移流
- `start_shadow_scanner.py` / `test_shadow_system.py` 子链实现缺失，不适合作为健康运行链看待

## 下一步
1. 收敛首页 leaderboard / 最近扫描区的视觉密度与风险标识
2. 收敛实时采集 / 合约分类区的 expander 标题和信息分层
3. 跑前端相关验证 + `scripts/project_self_check.py`
4. 仅暂存本轮前端相关文件并提交第二轮 UI 精修 commit

## 本轮只应关注文件
- `scripts/ui_probe.py`
- `scripts/project_self_check.py`
- `src/db.py`
- `src/historical_scanner.py`
- `STATE.md`
- `memory/2026-03-08.md`
