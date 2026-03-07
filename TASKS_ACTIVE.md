# TASKS_ACTIVE.md

## doing
- [ ] 修复 `src/dashboard_enhanced.py` 中 `None` / 空结果 / 直接索引导致的崩溃点
- [ ] 修复 `src/db.py::update_observed_contract_scan_result(...)` 的空结果保护
- [ ] 优化 `inject_styles()`、指标卡、空态/错误态、历史区信息密度与窄屏布局
- [ ] 跑前端相关验证与 `./venv/bin/python scripts/project_self_check.py`
- [ ] 继续观察 OpenClaw session transcript repair 是否复发；当前未见 `2026-03-07T13:44:26.670Z` 之后的新 repair

## done
- [x] `latest_scan` 主显示边界收敛到 `scanner -> save_scan -> observed_contracts.metadata.latest_scan -> dashboard`
- [x] `contract_name / capability_coverage / degraded_flags / priority_reason / summary / scan_time` 已在 scanner / db / dashboard 对齐
- [x] `docs/SCAN_SCHEMA_BOUNDARY.md` 与 `docs/SCHEMA_TECH_DEBT.md` 已建立
- [x] `docs/CODEBASE_CLEANUP_CANDIDATES.md` 已升级为 execution-grade cleanup guide
- [x] docs-first cleanup 已完成执行闭环：one-page map / wave1 / wave2 / wave3 command drafts / unified preflight checklist / final execution checklist
- [x] 已完成真实低风险 residue 迁移：
  - `test_mlx_performance.py`
  - `test_automation.py`
  - `test_full_automation.py`
  - `test_dapp_attack_demo.py`
  - `test_dapp_system.py`
  - `test_poa_generator.py`
  - `test_poa_integration.py`
  - `test_enhanced_analyzer.py`
  - `test_hybrid_kb.py`
  - `test_kb_v2.py`
  - `test_high_risk_demo.py`
- [x] 已完成 5 并行尾部审查：
  - shadow pair：`start_shadow_scanner.py` + `test_shadow_system.py`
  - runtime pair：`test_enhanced_monitor.py` + `test_proxy_analysis.py`
  - redteam pair：`test_attack_demo.py` + `test_e2e_redteam.py`
  - tracked hold review：`test_e2e_simplified.py`
  - runtime log check：未见 `2026-03-07T13:44:26.670Z` 之后的新 repair
- [x] 已再次确认：剩余尾部没有新的安全立即迁移对象
- [x] `./venv/bin/python scripts/project_self_check.py` 持续通过（含 integration 5/5）
- [x] 前端并行只读审查已完成，已拿到 `fresh-lobster` / `mellow-forest` / `neat-shoal` 的可执行结论

## dropped
- [x] 今晚继续直接推进高风险尾部迁移（先不做）
- [x] 把 runtime / redteam / shadow / tracked integration 残余继续并入当前安全迁移流（已否决）
- [x] 在 OpenClaw 刚恢复后继续高频 control-ui / reminder 注入实验（先不做）
- [x] 从剩余 root residue 中继续抽取下一个 real move 对象（本轮已否决）

## rules
- 只提交本轮相关文件
- 不被全仓库脏状态带偏
- 前端阶段只走单写入通道
- 先修崩溃点，再修样式与布局层级
- tracked 与 untracked 候选必须分开处理
- docs / continuity 提交与真实文件迁移提交不要混在同一个执行提交里
- `test_visual_evolution.py` 继续 defer
- `test_e2e_simplified.py` 继续 hold
- `test_attack_demo.py` / `test_e2e_redteam.py` / `test_shadow_system.py` / `start_shadow_scanner.py` 暂不作为下一批默认执行对象
