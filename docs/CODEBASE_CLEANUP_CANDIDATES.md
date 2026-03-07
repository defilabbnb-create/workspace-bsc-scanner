# Codebase Cleanup Candidates

Generated automatically to support phased cleanup before deep repo-wide self-check.

## Keep: core path

- `pages/batch_import.py`
- `pages/batch_scan.py`
- `scripts/hourly_contract_analyzer.py`
- `scripts/project_focus_audit.py`
- `scripts/project_self_check.py`
- `src/agents/ai_agent.py`
- `src/agents/bytecode_agent.py`
- `src/agents/dapp_agent.py`
- `src/agents/planning_agent.py`
- `src/agents/poa_agent.py`
- `src/agents/static_agent.py`
- `src/agents/synthesis_agent.py`
- `src/dapp_classifier.py`
- `src/dashboard.py`
- `src/dashboard_enhanced.py`
- `src/db.py`
- `src/historical_scanner.py`
- `src/monitor.py`
- `src/networks.py`
- `src/orchestrator/master_orchestrator.py`
- `src/scanner.py`

## P0: direct cleanup / move-out candidates


## P0: legacy UI candidates (review then isolate)

- 已核对：`src/attack_dashboard.py` / `src/professional_dashboard.py` / `src/offensive_monitor.py` 当前已不存在
- 结论：这部分候选清单已过期，无需继续清理

## P1: offensive / off-mainline candidates (isolate from main audits)

- `src/offensive/attack_reporter.py` — refs: 6
- `src/offensive/bytecode_analyzer.py` — refs: 0
- `src/offensive/exploit_generator.py` — refs: 6
- `src/offensive/frontrunning_bot.py` — refs: 0
- `src/offensive/fund_pool_detector.py` — refs: 6
- `src/offensive/multi_contract_analyzer.py` — refs: 6
- `src/offensive/poc_tester.py` — refs: 2
- `src/offensive_monitor.py` — refs: 1
- `src/telegram_sniper.py` — refs: 2

## P1: zero-reference candidates (review before delete)

- `analyze_datasets.py`
- `auto_code_executor.py`
- `auto_code_executor_cached.py`
- `bot_service.py`
- `bot_service_122b.py`
- `bot_service_code.py`
- `expand_vulnerability_db.py`
- `finetune/collect_examples.py`
- `finetune/continuous_scraper.py`
- `finetune/data/plan_b/sharegpt/shareGPT/change_info.py`
- `finetune/data/plan_b/sharegpt/shareGPT/check_jsonl_dataset.py`
- `finetune/data/plan_b/sharegpt/shareGPT/filter_continue.py`
- `finetune/data/plan_b/sharegpt/shareGPT/filter_data.py`
- `finetune/data/plan_b/sharegpt/shareGPT/to_jsonl_dataset.py`
- `finetune/data/plan_b/sharegpt/sharegpt_jsonl/tools/change_info.py`
- `finetune/data/plan_b/sharegpt/sharegpt_jsonl/tools/check_jsonl.py`
- `finetune/data/plan_b/sharegpt/sharegpt_jsonl/tools/convert_firefly_data_to_sharegpt.py`
- `finetune/download_fc_datasets.py`
- `finetune/examples/httpx-patterns/_client.py`
- `finetune/examples/mythril-modules/ether_thief.py`
- `finetune/examples/mythril-modules/suicide.py`
- `finetune/examples/mythril-modules/unchecked_retval.py`
- `finetune/examples/slither-detectors/incorrect_solc.py`
- `finetune/examples/slither-detectors/reentrancy_eth.py`
- `finetune/examples/slither-detectors/state.py`
- `finetune/examples/slither-detectors/tx_origin.py`
- `finetune/examples/web3py-patterns/contract.py`
- `finetune/examples/web3py-patterns/signing.py`
- `finetune/gen_training_data.py`
- `finetune/scrape_and_train.py`
- `finetune/scripts/analyze_dataset_quality.py`
- `finetune/scripts/analyze_stage_training.py`
- `finetune/scripts/archived/analysis/analyze_alpaca_cot.py`
- `finetune/scripts/archived/analysis/check_cross_model_duplicates.py`
- `finetune/scripts/archived/analysis/test_7b_long_context.py`
- `finetune/scripts/archived/analysis/test_chinese.py`
- `finetune/scripts/archived/cleaning/clean_122b_data.py`
- `finetune/scripts/archived/cleaning/clean_32b_data.py`
- `finetune/scripts/archived/cleaning/clean_32b_expansion.py`
- `finetune/scripts/archived/cleaning/clean_code_datasets.py`
- `finetune/scripts/archived/cleaning/clean_final_4_datasets.py`
- `finetune/scripts/archived/cleaning/clean_final_datasets.py`
- `finetune/scripts/archived/cleaning/clean_last_3_datasets.py`
- `finetune/scripts/archived/cleaning/clean_long_context.py`
- `finetune/scripts/archived/cleaning/clean_magpie_pro.py`
- `finetune/scripts/archived/cleaning/clean_needle_haystack.py`
- `finetune/scripts/archived/cleaning/clean_new_datasets.py`
- `finetune/scripts/archived/cleaning/clean_sage_code_reasoning.py`
- `finetune/scripts/archived/cleaning/clean_scvd.py`
- `finetune/scripts/archived/cleaning/clean_slither_audited.py`
- `finetune/scripts/archived/cleaning/clean_smart_contract_comments.py`
- `finetune/scripts/archived/cleaning/clean_smart_contracts.py`
- `finetune/scripts/archived/cleaning/clean_smart_contracts_v2.py`
- `finetune/scripts/archived/conversion/convert_crypto_whitepaper.py`
- `finetune/scripts/archived/conversion/convert_final_6_datasets.py`
- `finetune/scripts/archived/conversion/convert_gsm8k.py`
- `finetune/scripts/archived/conversion/convert_last_3_datasets.py`
- `finetune/scripts/archived/conversion/convert_livecodebench.py`
- `finetune/scripts/archived/conversion/convert_magpie_pro.py`
- `finetune/scripts/archived/conversion/convert_math500.py`
- `finetune/scripts/archived/conversion/convert_reasoning_code_advanced.py`
- `finetune/scripts/archived/conversion/convert_sage_code_reasoning.py`
- `finetune/scripts/archived/conversion/convert_scienceqa.py`
- `finetune/scripts/archived/conversion/convert_scvd.py`
- `finetune/scripts/archived/conversion/convert_slither_audited.py`
- `finetune/scripts/archived/conversion/convert_slither_to_jsonl.py`
- `finetune/scripts/archived/conversion/convert_smart_contract_comments.py`
- `finetune/scripts/archived/conversion/convert_yoyo_smart_contract.py`
- `finetune/scripts/archived/generation/extend_32b_intent_data.py`
- `finetune/scripts/archived/generation/generate_32b_intent_data.py`
- `finetune/scripts/archived/generation/generate_7b_data.py`
- `finetune/scripts/archived/generation/generate_7b_retrieval_data.py`
- `finetune/scripts/archived/generation/generate_bsc_data.py`
- `finetune/scripts/archived/generation/generate_chinese_data.py`
- `finetune/scripts/archived/generation/generate_crawler_data.py`
- `finetune/scripts/archived/generation/prepare_122b_data.py`
- `finetune/scripts/auto_clean_dedup.py`
- `finetune/scripts/auto_diagnosis.py`
- `finetune/scripts/build_global_index.py`
- `finetune/scripts/check_before_action.py`
- `finetune/scripts/classify_data.py`
- `finetune/scripts/clean_dataset.py`
- `finetune/scripts/cleanup_32b_unused.py`
- `finetune/scripts/comprehensive_audit.py`
- `finetune/scripts/convert_to_mlx_format.py`
- `finetune/scripts/deduplicate.py`
- `finetune/scripts/deep_optimization_analysis.py`
- `finetune/scripts/deep_quality_analysis.py`
- `finetune/scripts/download_datasets.py`
- `finetune/scripts/download_function_calling.py`
- `finetune/scripts/download_qwen35_datasets.py`
- `finetune/scripts/fast_sample.py`
- `finetune/scripts/fix_dolly_15k.py`
- `finetune/scripts/incremental_dedup.py`
- `finetune/scripts/optimize_9b_dataset.py`
- `finetune/scripts/optimize_9b_dataset_v2.py`
- `finetune/scripts/optimize_9b_dataset_v3.py`
- `finetune/scripts/organize_scripts.py`
- `finetune/scripts/prepare_32b_config.py`
- `finetune/scripts/prepare_32b_conversation.py`
- `finetune/scripts/prepare_32b_coordinator.py`
- `finetune/scripts/prepare_32b_dataset.py`
- `finetune/scripts/prepare_qwen35_dataset.py`
- `finetune/scripts/prepare_stage3_data.py`
- `finetune/scripts/prepare_stage3_v2.py`
- `finetune/scripts/quality_filter_all.py`
- `finetune/scripts/quick_dedup_merge.py`
- `finetune/scripts/quick_quality_analysis.py`
- `finetune/scripts/stage_strategy_analysis.py`
- `finetune/scripts/test_9b_direct.py`
- `finetune/scripts/test_9b_direct_v2.py`
- `finetune/scripts/test_9b_full.py`
- `finetune/scripts/test_9b_model.py`
- `finetune/scripts/test_9b_no_proxy.py`
- `finetune/scripts/test_9b_simple.py`
- `finetune/scripts/test_seed_consistency.py`
- `finetune/scripts/training_logger.py`
- `finetune/test_122b_stage1.py`
- `integrate_monitor_optimizations.py`
- `integrate_optimizations.py`

## Keep / compat note: CLI entrypoints

- `main.py`
  - 定位：主链聚合 CLI 入口
  - 当前承载：`scan` / `batch` / `monitor` / `dashboard` / `update` / `test`
  - 处理建议：`keep_as_primary_cli`
- `scan.py`
  - 定位：兼容式轻量 CLI
  - 当前承载：`scan` / `batch` / `monitor` / `leaderboard` / `stats`
  - 处理建议：`keep_as_compat_cli_until_callers_are_reduced`
- `start_shadow_scanner.py`
  - 定位：shadow 子链旧入口
  - 处理建议：见 `P2A: near-stale shadow chain`

## P2A: near-stale shadow chain

- 入口仍在：`start_shadow_scanner.py`
- 测试仍在：`test_shadow_system.py`
- 实现缺失：`src/shadow_scanner.py`、`src/audit_report.py`
- 当前 git 状态：上述 4 个路径当前都不是 tracked 主线文件
- 目标落点建议：若后续确需保留历史残留，可统一归档到 `archive/shadow-residue/`；当前不建议为其创建新的运行面
- 判断：该链路当前属于“入口/测试残留，但实现已缺失”的近失效子链，应优先从主链 cleanup 视野中隔离。

## P2B: root test migration candidates

- shadow
  - `test_shadow_system.py`
  - 建议：`archive_or_isolate_first`
- redteam / attack
  - `test_attack_demo.py`
  - `test_dapp_attack_demo.py`
  - `test_e2e_redteam.py`
  - 建议：`isolate_from_main_audits`
  - 当前状态：上述文件当前存在且均为 untracked，不应混入主链验证/展示路径
  - 第一轮迁移提示：偏攻防演示/红队复现 harness，宜迁往 `security-repro/redteam/` 或 `manual-suite/redteam-demos/`
  - 现有结构兼容提示：若避免新增顶级目录，也可落到 `legacy/redteam/` 或 `test/redteam/`，后续再统一整编
- demo / experimental
  - `test_automation.py`
  - `test_full_automation.py`
  - `test_high_risk_demo.py`
  - `test_mlx_performance.py`
  - `test_visual_evolution.py`
  - 建议：`move_to_experiments_or_manual_suite`
  - 备注：这是当前最适合先做文档级/迁移级处理的安全桶；不要把 `*_attack_demo.py` 混入此桶
  - 当前状态：上述文件当前均存在，但都不是 tracked 主线文件，可作为后续迁移/忽略优先候选
  - 第一轮迁移提示：`test_automation.py` / `test_full_automation.py` 偏 assistant 自动化残留，`test_mlx_performance.py` 偏本地性能实验，`test_visual_evolution.py` 偏 telegram/async 视觉化实验，`test_high_risk_demo.py` 虽引用 `src.scanner` 但更接近 demo harness，整体宜先迁往 experiments 或 manual suite
  - 逐文件落点（第一轮）：assistant 自动化残留（`test_automation.py`、`test_full_automation.py`）→ `experiments/assistant-automation/`；性能实验（`test_mlx_performance.py`）→ `experiments/perf-local/`；telegram/async 视觉化实验（`test_visual_evolution.py`）→ `experiments/telegram-visual/`；scanner demo harness（`test_high_risk_demo.py`）→ `manual-suite/scanner-demos/`
  - 现有结构兼容提示：若避免新增顶级目录，也可先落到 `legacy/experiments/`、`scripts/benchmarks/`、`test/manual_demos/` 等既有树下
- analysis / poa / misc
  - `test_dapp_system.py`
  - `test_e2e_simplified.py`
  - `test_enhanced_analyzer.py`
  - `test_enhanced_monitor.py`
  - `test_hybrid_kb.py`
  - `test_kb_v2.py`
  - `test_poa_generator.py`
  - `test_poa_integration.py`
  - `test_production_upgrade.py`
  - `test_proxy_analysis.py`
  - 建议：`review_case_by_case_before_move`
  - 第一轮分层建议：analysis（`test_dapp_system.py`、`test_enhanced_analyzer.py`、`test_enhanced_monitor.py`、`test_hybrid_kb.py`、`test_kb_v2.py`、`test_proxy_analysis.py`）、poa（`test_poa_generator.py`、`test_poa_integration.py`）、integration_like（`test_e2e_simplified.py`、`test_production_upgrade.py`）
  - 当前 git 状态补充：analysis / poa 子集当前均为 untracked；`integration_like` 中 `test_e2e_simplified.py` 为 tracked，而 `test_production_upgrade.py` 为 untracked，应避免把这一子类当成同质对象批量处理
  - 第一轮迁移提示：analysis 子集整体更像历史专题分析/验证 harness（dapp、enhanced monitor、hybrid kb、proxy），宜先迁往 manual-review 或 analysis-lab；poa 子集更像 Foundry/PoA 生成与集成验证残留，宜迁往 manual-suite 或 security-repro 区
  - 逐文件落点（第一轮）：`test_dapp_system.py` / `test_enhanced_analyzer.py` → `analysis-lab/dapp/`；`test_enhanced_monitor.py` / `test_proxy_analysis.py` → `analysis-lab/runtime-monitoring/`；`test_hybrid_kb.py` / `test_kb_v2.py` → `analysis-lab/kb-evolution/`；`test_poa_generator.py` / `test_poa_integration.py` → `security-repro/poa-generation/`
  - 现有结构兼容提示：若避免新增顶级目录，也可优先放入 `legacy/analysis/`、`test/poa/`、`test/runtime_monitoring/` 等既有或相近树位
  - tracked 项提示：`test_e2e_simplified.py` 已进入单独审查队列；在未确认其与当前主链/验证流程脱钩前，不应按实验残留迁出
  - 单独审查结论（第一轮）：该文件当前更像 Forge/PoA 复现型 E2E harness，而不是普通 root-level demo 脚本；因其为 tracked，暂维持 keep_pending_review，不进入首批迁移桶
  - 第二轮引用核对：当前未发现它在 cleanup 文档主链里承担常规入口角色，仍按“tracked 但非首批迁移对象”处理
  - 当前建议动作：保持原位、仅在后续确认无主线验证依赖后再决定是否迁往 `security-repro/e2e/` 或保留为 tracked regression harness

## P2: referenced but non-core review list

> 已复核：本节存在一批**历史失效引用**，不应直接视为当前活跃依赖。
>
> 当前已确认的失效引用链包括：
> - `src/bsc_chain.py <- src/shadow_scanner.py`
> - `src/cache_manager.py <- integrate_optimizations.py` / `src/smart_alerter.py`
> - `src/code_fingerprint.py <- integrate_monitor_optimizations.py`
> - `src/comprehensive_vulnerability_db.py <- expand_vulnerability_db.py`
> - `src/dapp_analyzer.py <- src/enhanced_poa_generator.py`
> - `src/distributed_scanner.py <- integrate_optimizations.py`
> - `src/enhanced_assistant.py <- bot_service_122b.py`
> - `src/enhanced_poa_generator.py <- integrate_optimizations.py`
> - `src/ml_risk_scorer.py <- integrate_optimizations.py`
> - `src/multi_level_features.py <- src/smart_matcher_v2.py`
> - `src/optimized_prompts_v2.py <- src/enhanced_assistant.py`
> - `src/parallel_decompiler.py <- integrate_monitor_optimizations.py`
> - `src/redundant_monitor.py <- integrate_monitor_optimizations.py`
> - `src/risk_prescorer.py <- integrate_monitor_optimizations.py`
> - `src/slither_integration.py <- integrate_optimizations.py`
> - `src/smart_alerter.py <- integrate_optimizations.py`
> - `src/static_analyzer.py <- src/shadow_scanner.py`
> - `src/telegram_pusher.py <- src/offensive_monitor.py` / `src/smart_alerter.py`
> - `src/tiered_analyzer.py <- integrate_monitor_optimizations.py`
> - `src/ultimate_agent.py <- src/enhanced_assistant.py`
> - `src/unified_client.py <- src/audit_report.py` / `src/poa_generator.py`
> - `src/universal_router.py <- src/assistant_122b.py` / `src/enhanced_assistant.py`
> - `src/validator.py <- src/enhanced_poa_generator.py`
> - `src/vulnerability_kb_v2.py <- expand_vulnerability_db.py` / `src/comprehensive_vulnerability_db.py`
>
> 当前仍可确认的**真实存在引用**主要集中在：
> - 主链/运行时：`src/orchestrator/*`、`src/monitor.py`、`src/scanner.py`、`src/agents/*`
> - 测试与验证：`tests/*`、`test_*.py`、`scripts/test_*.py`
> - 运维脚本：`scripts/db_daemon.py`、`scripts/elite_daemon.py`、`scripts/monitor_memory.py`
>
> 进一步提纯后，剩余值得单独跟踪的**活跃非主链引用**主要是：
> - 入口/启动链：`main.py`、`scan.py`、`start_shadow_scanner.py`
>   - 现状：`main.py` / `scan.py` 仍承载真实 CLI 入口；`start_shadow_scanner.py` 属于 shadow 子链启动脚本，应与主链隔离看待
>   - 进一步核对：`main.py` 当前同时承载 scanner / monitor / dashboard / vulnerability DB / stress-test 入口，属于主链聚合 CLI；`scan.py` 仍是 scanner / batch / monitor 的兼容式轻量 CLI；`start_shadow_scanner.py` 当前仍引用 `src.shadow_scanner` / `src.audit_report`，但这两个文件在当前仓库中已不存在，说明该入口本身也已接近历史残留
>   - shadow 相关残留当前表现为“入口/测试仍在、实现已缺失”：`start_shadow_scanner.py` / `test_shadow_system.py` 仍存在，而实现侧 `src.shadow_scanner.py` / `src.audit_report.py` 已不存在
> - 辅助运维脚本：`scripts/optimize_memory.py`、`scripts/setup_testnet.py`
> - 根目录零散实验/验证脚本：`test_*.py`
>   - 当前已见集合包括：`test_attack_demo.py`、`test_automation.py`、`test_dapp_attack_demo.py`、`test_dapp_system.py`、`test_e2e_redteam.py`、`test_e2e_simplified.py`、`test_enhanced_analyzer.py`、`test_enhanced_monitor.py`、`test_full_automation.py`、`test_high_risk_demo.py`、`test_hybrid_kb.py`、`test_kb_v2.py`、`test_mlx_performance.py`、`test_poa_generator.py`、`test_poa_integration.py`、`test_production_upgrade.py`、`test_proxy_analysis.py`、`test_shadow_system.py`、`test_visual_evolution.py`
>   - 可继续按主题拆分为：shadow（`test_shadow_system.py`）、redteam/attack（`test_attack_demo.py`、`test_dapp_attack_demo.py`、`test_e2e_redteam.py`）、demo/experimental（`test_automation.py`、`test_full_automation.py`、`test_high_risk_demo.py`、`test_mlx_performance.py`、`test_visual_evolution.py`）、analysis/poa/misc（`test_dapp_system.py`、`test_e2e_simplified.py`、`test_enhanced_analyzer.py`、`test_enhanced_monitor.py`、`test_hybrid_kb.py`、`test_kb_v2.py`、`test_poa_generator.py`、`test_poa_integration.py`、`test_production_upgrade.py`、`test_proxy_analysis.py`）
>
> 结论：P2 清单当前更适合作为“待复核历史依赖 + 少量活跃非主链依赖”的混合列表使用。

- `src/agents/base_agent.py`
  - ref by `src/orchestrator/master_orchestrator.py`
- `src/ai_auditor.py`
  - ref by `tests/test_scanner.py`
- `src/async_analyzer.py`
  - ref by `src/monitor.py`
  - ref by `test_proxy_analysis.py`
  - ref by `test_visual_evolution.py`
- `src/audit_report.py`
  - ref by `start_shadow_scanner.py`
  - ref by `test_shadow_system.py`
- `src/batch_scanner.py`
  - ref by `scan.py`
  - ref by `src/dashboard_enhanced.py`
- `src/bsc_chain.py`
  - ref by `src/monitor.py`
  - ref by `src/shadow_scanner.py`
  - ref by `test_attack_demo.py`
  - ref by `test_proxy_analysis.py`
  - ref by `tests/stress_test.py`
- `src/bsc_chain_v2.py`
  - ref by `src/agents/planning_agent.py`
  - ref by `tests/test_integration.py`
- `src/cache_manager.py`
  - ref by `integrate_optimizations.py`
  - ref by `src/smart_alerter.py`
- `src/cloud_intelligence.py`
  - ref by `test_hybrid_kb.py`
- `src/code_fingerprint.py`
  - ref by `integrate_monitor_optimizations.py`
- `src/comprehensive_vulnerability_db.py`
  - ref by `expand_vulnerability_db.py`
- `src/config.py`
  - ref by `src/ai_auditor.py`
  - ref by `src/api.py`
  - ref by `src/bsc_chain.py`
  - ref by `src/bsc_chain_v2.py`
  - ref by `src/db.py`
- `src/dapp_analyzer.py`
  - ref by `src/async_analyzer.py`
  - ref by `src/enhanced_poa_generator.py`
  - ref by `test_dapp_system.py`
  - ref by `test_e2e_redteam.py`
  - ref by `test_enhanced_analyzer.py`
- `src/dapp_specialist.py`
  - ref by `src/async_analyzer.py`
- `src/dashboard_common.py`
  - 备注：其引用方 `src/attack_dashboard.py` / `src/professional_dashboard.py` 当前已不存在，属于过期引用链
- `src/db_optimizer.py`
  - ref by `scripts/db_daemon.py`
- `src/distributed_scanner.py`
  - ref by `integrate_optimizations.py`
- `src/enhanced_assistant.py`
  - ref by `bot_service_122b.py`
  - ref by `test_automation.py`
  - ref by `test_full_automation.py`
- `src/enhanced_poa_generator.py`
  - ref by `integrate_optimizations.py`
- `src/hybrid_vulnerability_kb.py`
  - ref by `test_hybrid_kb.py`
- `src/llm_analyzer.py`
  - ref by `scripts/test_llm_analyzer.py`
- `src/memory_optimizer.py`
  - ref by `scripts/monitor_memory.py`
  - ref by `scripts/optimize_memory.py`
- `src/ml_risk_scorer.py`
  - ref by `integrate_optimizations.py`
- `src/model_router.py`
  - ref by `scripts/test_router.py`
  - ref by `src/unified_client.py`
- `src/multi_level_features.py`
  - ref by `src/smart_matcher_v2.py`
  - ref by `test_kb_v2.py`
- `src/optimized_prompts_v2.py`
  - ref by `src/enhanced_assistant.py`
- `src/parallel_decompiler.py`
  - ref by `integrate_monitor_optimizations.py`
- `src/poa_generator.py`
  - ref by `test_poa_generator.py`
- `src/redundant_monitor.py`
  - ref by `integrate_monitor_optimizations.py`
- `src/report.py`
  - ref by `scan.py`
  - ref by `tests/test_e2e.py`
  - ref by `tests/test_scanner.py`
- `src/risk_prescorer.py`
  - ref by `integrate_monitor_optimizations.py`
- `src/scan_optimizer.py`
  - ref by `scripts/elite_daemon.py`
- `src/shadow_scanner.py`
  - ref by `start_shadow_scanner.py`
  - ref by `test_shadow_system.py`
- `src/slither_integration.py`
  - ref by `integrate_optimizations.py`
  - ref by `src/agents/static_agent.py`
- `src/smart_alerter.py`
  - ref by `integrate_optimizations.py`
- `src/smart_matcher_v2.py`
  - ref by `test_kb_v2.py`
- `src/static_analyzer.py`
  - ref by `scripts/test_llm_analyzer.py`
  - ref by `src/agents/static_agent.py`
  - ref by `src/shadow_scanner.py`
  - ref by `test_production_upgrade.py`
  - ref by `tests/mock_test.py`
- `src/telegram_pusher.py`
  - ref by `src/offensive_monitor.py`
  - ref by `src/scanner.py`
  - ref by `src/smart_alerter.py`
- `src/test_environment.py`
  - ref by `scripts/setup_testnet.py`
- `src/tiered_analyzer.py`
  - ref by `integrate_monitor_optimizations.py`
- `src/ultimate_agent.py`
  - ref by `src/enhanced_assistant.py`
- `src/unified_client.py`
  - ref by `scripts/test_router.py`
  - ref by `src/audit_report.py`
  - ref by `src/poa_generator.py`
  - ref by `test_e2e_redteam.py`
  - ref by `test_enhanced_analyzer.py`
- `src/universal_router.py`
  - ref by `src/assistant_122b.py`
  - ref by `src/enhanced_assistant.py`
- `src/validator.py`
  - ref by `src/agents/poa_agent.py`
  - ref by `src/enhanced_poa_generator.py`
  - ref by `test_e2e_redteam.py`
- `src/vulnerability_database.py`
  - ref by `main.py`
- `src/vulnerability_kb_v2.py`
  - ref by `expand_vulnerability_db.py`
  - ref by `src/comprehensive_vulnerability_db.py`
  - ref by `test_kb_v2.py`
- `tests/stress_test.py`
  - ref by `main.py`

## Landing-zone note

- 当前文档中的 `experiments/*`、`manual-suite/*`、`analysis-lab/*`、`security-repro/*`、`archive/*` 均为建议落点命名，不代表这些目录已创建。
- 在进入真实迁移动作前，应先确认是否采用这些目录名，避免文档先行制造新的结构漂移。
- 当前仓库已存在可承载历史/实验内容的目录族：`legacy/`、`reports/`、`docs/`、`test/`、`tests/`、`scripts/`；若后续不想引入新顶级目录，可优先考虑在既有结构下收容。

## Migration rehearsal table (docs-only)

### demo / experimental
- `test_automation.py` -> `legacy/experiments/assistant_automation/` (`rehearse_move_only`)
- `test_full_automation.py` -> `legacy/experiments/assistant_automation/` (`rehearse_move_only`)
- `test_mlx_performance.py` -> `scripts/benchmarks/mlx/` (`rehearse_move_only`)
- `test_visual_evolution.py` -> `legacy/experiments/telegram_visual/` (`rehearse_move_only`)
- `test_high_risk_demo.py` -> `test/manual_demos/scanner/` (`rehearse_move_only`)

### analysis
- `test_dapp_system.py` -> `legacy/analysis/dapp/` (`rehearse_move_only`)
- `test_enhanced_analyzer.py` -> `legacy/analysis/dapp/` (`rehearse_move_only`)
- `test_enhanced_monitor.py` -> `test/runtime_monitoring/` (`rehearse_move_only`)
- `test_proxy_analysis.py` -> `test/runtime_monitoring/` (`rehearse_move_only`)
- `test_hybrid_kb.py` -> `legacy/analysis/kb_evolution/` (`rehearse_move_only`)
- `test_kb_v2.py` -> `legacy/analysis/kb_evolution/` (`rehearse_move_only`)

### poa / redteam
- `test_poa_generator.py` -> `test/poa/` (`rehearse_move_only`)
- `test_poa_integration.py` -> `test/poa/` (`rehearse_move_only`)
- `test_attack_demo.py` -> `legacy/redteam/` (`rehearse_move_only`)
- `test_dapp_attack_demo.py` -> `legacy/redteam/` (`rehearse_move_only`)
- `test_e2e_redteam.py` -> `test/redteam/` (`rehearse_move_only`)

### tracked / special
- `test_e2e_simplified.py` -> `test/poa/` or `security-repro/e2e/` (`keep_pending_review`)
- `test_production_upgrade.py` -> `legacy/analysis/` or `test/manual_demos/` (`defer_until_tracked_peer_resolved`)
- `test_shadow_system.py` -> `archive/shadow-residue/` (`archive_only_if_needed`)
- `start_shadow_scanner.py` -> `archive/shadow-residue/` (`archive_only_if_needed`)

## Pilot migration order (docs-only)

### First-wave safest candidates
1. `test_mlx_performance.py`
   - 理由：untracked、耦合最低、bench/perf 属性明确，适合作为首个真实迁移演练样板
2. `test_automation.py`
   - 理由：untracked、体量小、assistant 自动化残留边界清晰
3. `test_full_automation.py`
   - 理由：untracked、与 `test_automation.py` 同族，可在样板成功后并入第二步
4. `test_dapp_attack_demo.py`
   - 理由：untracked、偏独立攻击模拟，主链耦合低于其他 redteam 项

### Defer from first-wave pilot
- `test_visual_evolution.py`：虽为 demo，但仍触达 telegram/async 分析组件，放第二波
- `test_high_risk_demo.py`：直接引用 `src.scanner`，先不拿它做第一批样板
- `test_enhanced_monitor.py` / `test_proxy_analysis.py`：与运行态分析链更近，延后
- `test_attack_demo.py` / `test_e2e_redteam.py`：redteam 攻击链耦合更高，延后
- `test_e2e_simplified.py`：tracked，继续 `keep_pending_review`

## First pilot execution sketch (docs-only)

### Candidate: `test_mlx_performance.py`
- 推荐目标：优先考虑现有结构 `scripts/benchmarks/mlx/test_mlx_performance.py`
- 原因：该文件表现为本地 `localhost:1234` 压测/并发/结构化输出测试，更像 bench utility，而不是主测试树核心用例
- 预演步骤：
  1. 仅在目录命名确认后创建目标目录
  2. 执行单文件移动（不要与其他候选混批）
  3. 用 `grep` 检查是否仍有 root-level 路径引用
  4. 若保留为 Python 工具，执行最小 `py_compile`/静态检查
  5. 单独提交，保持可回退
- 风险：主要是命名漂移，不是主链运行风险
- 回退：候选当前为 untracked，回退成本极低

### Second-wave bridge
- `test_automation.py`：可作为 `test_mlx_performance.py` 成功后的同级低风险样板
- `test_full_automation.py`：可在 assistant 自动化族统一处理时并入
- `test_visual_evolution.py`：继续延后，待 telegram/async 耦合再审

## Second-wave automation family sketch (docs-only)

### automation pair
- `test_automation.py`
  - 信号：体量小（约 828 bytes），核心依赖集中在 `EnhancedAssistant122B`
  - 倾向：更像 assistant automation residue，而非主线回归
- `test_full_automation.py`
  - 信号：存在 `test_scenario(...)` 与 `main()`，同样围绕 `EnhancedAssistant122B`
  - 倾向：与 `test_automation.py` 属同一家族，但体量更大，适合作为第二步而不是第一刀

### suggested landing
- 首选：`legacy/experiments/assistant_automation/`
- 原则：automation family 单独成组，不与 `test_visual_evolution.py` 这类 telegram/async 视觉化实验混批

### execution notes
1. 先完成 `test_mlx_performance.py` 单文件样板
2. automation family 再作为第二波单家族处理
3. 若后续真实迁移，优先 `test_automation.py` 再 `test_full_automation.py`
4. 仍保持单提交、单家族、单落点

## Third-wave / defer boundary (docs-only)

### defer: `test_visual_evolution.py`
- 原因：当前直接触达 `src.telegram_sniper` 与 `src.async_analyzer`，属于 messaging/async side-effect 邻近区
- 判断：虽然仍是 untracked，但不应与 automation residue 同批，也不适合作为首三刀样板

### candidate for wave3: `test_dapp_attack_demo.py`
- 原因：当前表现为独立攻击模拟脚本（lending / dex / staking），边界比 `test_attack_demo.py` / `test_e2e_redteam.py` 更清晰
- 前置条件：需在 wave1（mlx bench）与 wave2（automation family）都 clean 收口后，才进入第三波
- 倾向落点：`legacy/redteam/`

## Unified cleanup preflight checklist (docs-only)
1. 确认目标文件已进入 active cleanup doc 且 bucket 已明确定义
2. 确认 tracked / untracked 状态，不混批处理
3. 确认目标落点与父目录策略（已有目录优先）
4. 确认本次只处理单文件或单家族，不跨 family 混批
5. 在真实迁移前检查 root-level 文本引用
6. 迁移后只做最小相关验证（如 `py_compile` / focused grep）
7. 保持单提交边界，避免把目录创建、家族移动、其他 residue 混进同一次提交
8. 预先定义回退方式；untracked 候选应保持可立即撤销

## One-page execution map (docs-only)

| Phase | Candidate | Mode | Proposed landing | Gate | Note |
|---|---|---|---|---|---|
| wave1 | `test_mlx_performance.py` | single-file pilot | `scripts/benchmarks/mlx/` | untracked + bench boundary clear | lowest coupling |
| wave2a | `test_automation.py` | automation family start | `legacy/experiments/assistant_automation/` | only after wave1 clean close | small same-family residue |
| wave2b | `test_full_automation.py` | automation family follow-up | `legacy/experiments/assistant_automation/` | follow wave2a, keep same family | larger same-family body |
| wave3 | `test_dapp_attack_demo.py` | redteam isolated simulation | `legacy/redteam/` | only after wave1+wave2 | clearer boundary than other redteam files |
| defer | `test_visual_evolution.py` | delayed | `legacy/experiments/telegram_visual/` | wait for side-effect review | telegram + async coupling |
| hold | `test_e2e_simplified.py` | tracked review path | `test/poa/` or `security-repro/e2e/` | separate tracked review | forge/poa-adjacent tracked file |

### commit / rollback notes
- `wave1` 应保持单提交
- `wave2a` 与 `wave2b` 可拆成两个提交；若未来合并，也必须保持单 family 边界
- `wave3` 不得与 defer 项同批
- tracked hold 项必须进入独立审查流
- 回退优先级：只回退当前 wave 涉及文件；若创建了新目录，仅在空目录时移除

## Wave1 command draft (docs-only)

### target
- `test_mlx_performance.py` -> `scripts/benchmarks/mlx/test_mlx_performance.py`

### preconditions
- 当前确认：`test_mlx_performance.py` 为 untracked 且未被 ignore
- 当前确认：`scripts/` 已存在，但 `scripts/benchmarks/` 与 `scripts/benchmarks/mlx/` 尚不存在
- 当前信号：文件内容围绕 `BASE_URL = http://localhost:1234`、并发压测、结构化输出，符合 bench utility 判断

### command sketch
1. `mkdir -p scripts/benchmarks/mlx`
2. `mv test_mlx_performance.py scripts/benchmarks/mlx/test_mlx_performance.py`
3. `grep -RIn -- "test_mlx_performance.py" .`
4. `./venv/bin/python -m py_compile scripts/benchmarks/mlx/test_mlx_performance.py`
5. `git add scripts/benchmarks/mlx/test_mlx_performance.py`
6. `git commit -m "chore: relocate mlx performance bench script"`

### rollback sketch
1. `mv scripts/benchmarks/mlx/test_mlx_performance.py test_mlx_performance.py`
2. `rmdir scripts/benchmarks/mlx`（仅空目录）
3. `rmdir scripts/benchmarks`（仅空目录）
4. `git restore --staged scripts/benchmarks/mlx/test_mlx_performance.py`（若只做过暂存）

### post-move minimal validation
- 确认新路径存在且 root 旧路径消失
- `grep` 结果仅剩文档/预期引用
- `py_compile` 通过
- staging 区无无关文件

## Wave2 command draft (docs-only)

### target family
- `test_automation.py` -> `legacy/experiments/assistant_automation/test_automation.py`
- `test_full_automation.py` -> `legacy/experiments/assistant_automation/test_full_automation.py`

### preconditions
- 当前确认：两者均为 untracked 且未被 ignore
- 当前确认：`legacy/` 已存在，但 `legacy/experiments/` 与 `legacy/experiments/assistant_automation/` 尚不存在
- 当前信号：两者都围绕 `EnhancedAssistant122B`，符合 automation family residue 判断

### wave2a command sketch
1. `mkdir -p legacy/experiments/assistant_automation`
2. `mv test_automation.py legacy/experiments/assistant_automation/test_automation.py`
3. `grep -RIn -- "test_automation.py" .`
4. `./venv/bin/python -m py_compile legacy/experiments/assistant_automation/test_automation.py`
5. `git add legacy/experiments/assistant_automation/test_automation.py`
6. `git commit -m "chore: relocate assistant automation residue"`

### wave2b command sketch
1. `mv test_full_automation.py legacy/experiments/assistant_automation/test_full_automation.py`
2. `grep -RIn -- "test_full_automation.py" .`
3. `./venv/bin/python -m py_compile legacy/experiments/assistant_automation/test_full_automation.py`
4. `git add legacy/experiments/assistant_automation/test_full_automation.py`
5. `git commit -m "chore: relocate full automation residue"`

### rollback / validation notes
- 若 `wave2a` 失败，只回退 `test_automation.py`，不要提前处理 `test_full_automation.py`
- 每步后确认：旧 root 路径消失、新路径存在
- 每步后只对当前移动文件做 `py_compile`
- staging 区始终只允许当前 wave 文件

## Wave3 command draft (docs-only)

### target
- `test_dapp_attack_demo.py` -> `legacy/redteam/test_dapp_attack_demo.py`

### preconditions
- 当前确认：`test_dapp_attack_demo.py` 为 untracked 且未被 ignore
- 当前确认：`legacy/` 已存在，但 `legacy/redteam/` 尚不存在
- 当前信号：文件内容主要由 `simulate_lending_protocol_attack()`、`simulate_dex_attack()`、`simulate_staking_attack()` 构成，符合独立攻击演示 residue 判断
- 当前 gate：仅在 wave1 与 wave2 都 clean 收口后执行

### command sketch
1. `mkdir -p legacy/redteam`
2. `mv test_dapp_attack_demo.py legacy/redteam/test_dapp_attack_demo.py`
3. `grep -RIn -- "test_dapp_attack_demo.py" .`
4. `./venv/bin/python -m py_compile legacy/redteam/test_dapp_attack_demo.py`
5. `git add legacy/redteam/test_dapp_attack_demo.py`
6. `git commit -m "chore: relocate dapp attack demo residue"`

### rollback sketch
1. `mv legacy/redteam/test_dapp_attack_demo.py test_dapp_attack_demo.py`
2. `rmdir legacy/redteam`（仅空目录）
3. `git restore --staged legacy/redteam/test_dapp_attack_demo.py`（若只做过暂存）

### validation notes
- 不与 `test_attack_demo.py` 或 `test_e2e_redteam.py` 混批
- 确认新路径存在、root 旧路径消失
- 只对当前移动文件做 `py_compile`
- staging 区仅允许当前 redteam 文件

## Final execution checklist (docs-only)

1. 确认目标文件已进入 `wave1 / wave2 / wave3 / defer / hold` 执行图
2. 确认 `tracked / untracked` 状态；tracked 项不得混入 untracked 迁移流
3. 确认目标目录策略与父目录是否存在
4. 确认本次只处理单文件或单家族
5. 迁移前执行 `grep` 检查 root-level 文本引用
6. 执行移动命令
7. 迁移后仅做最小验证（`py_compile` / focused grep）
8. `git add` 仅加入当前目标文件
9. `git diff --cached` 复核 staging 区
10. 使用 wave 对应提交信息单独提交
11. 预留立即回退命令；若前一 wave 失败，后一 wave 不得启动

### wave commit messages
- wave1: `chore: relocate mlx performance bench script`
- wave2a: `chore: relocate assistant automation residue`
- wave2b: `chore: relocate full automation residue`
- wave3: `chore: relocate dapp attack demo residue`

### dir creation map
- wave1: `scripts/benchmarks/mlx`
- wave2: `legacy/experiments/assistant_automation`
- wave3: `legacy/redteam`

### guardrails
- `test_visual_evolution.py` 继续 defer，先完成 telegram/async side-effect 审查
- `test_e2e_simplified.py` 继续 hold，必须走独立 tracked review 流
- 不要把 docs 变更与真实文件迁移提交混在同一个执行提交中，除非明确要这么做


## Post-execution tail review (2026-03-07)

### 已完成真实迁移（截至当前）
- `test_mlx_performance.py` -> `scripts/benchmarks/mlx/test_mlx_performance.py`
- `test_automation.py` -> `legacy/experiments/assistant_automation/test_automation.py`
- `test_full_automation.py` -> `legacy/experiments/assistant_automation/test_full_automation.py`
- `test_dapp_attack_demo.py` -> `legacy/redteam/test_dapp_attack_demo.py`
- `test_dapp_system.py` -> `legacy/analysis/dapp/test_dapp_system.py`
- `test_poa_generator.py` -> `test/poa/test_poa_generator.py`
- `test_poa_integration.py` -> `test/poa/test_poa_integration.py`
- `test_enhanced_analyzer.py` -> `legacy/analysis/dapp/test_enhanced_analyzer.py`
- `test_hybrid_kb.py` -> `legacy/analysis/kb_evolution/test_hybrid_kb.py`
- `test_kb_v2.py` -> `legacy/analysis/kb_evolution/test_kb_v2.py`
- `test_high_risk_demo.py` -> `test/manual_demos/scanner/test_high_risk_demo.py`

### 剩余 root residue（二次分层）

#### hold
- `test_e2e_simplified.py`
  - tracked
  - forge / poa 邻近
  - 保持独立审查流，不并入 untracked cleanup

#### defer
- `test_visual_evolution.py`
  - 触达 `src.telegram_sniper` / `src.async_analyzer`
  - 保持 side-effect review 前延后

#### 延后（runtime / analysis 邻近）
- `test_enhanced_monitor.py`
- `test_proxy_analysis.py`
- `test_production_upgrade.py`
  - 其中 `test_production_upgrade.py` 继续保持 `defer_until_tracked_peer_resolved`

#### 延后（redteam 高耦合）
- `test_attack_demo.py`
- `test_e2e_redteam.py`

#### archive / shadow
- `test_shadow_system.py`
  - 与 `start_shadow_scanner.py` 同属 shadow residue
  - 实现侧缺失，暂不作为正常运行链处理

### 当前执行判断
- 低风险可迁移收益已大体兑现
- 剩余对象进入尾部高耦合区
- 下一步默认不再直接迁移剩余 root residue；优先收口、复盘、单独审查

### Tail disposal table (execution follow-up)

| file | git state | current signals | bucket | default action | later landing / note |
|---|---|---|---|---|---|
| `test_e2e_simplified.py` | tracked | `forge` / `subprocess.run` / `test/poa/*` | hold | keep in place | only revisit in dedicated tracked review stream |
| `test_visual_evolution.py` | untracked | `src.telegram_sniper` / `src.async_analyzer` | defer | no move now | review side effects before any relocation |
| `test_enhanced_monitor.py` | untracked | `src.monitor` | delayed-runtime | no move now | candidate `test/runtime_monitoring/` only after isolated runtime review |
| `test_proxy_analysis.py` | untracked | `src.bsc_chain` / `src.async_analyzer` | delayed-runtime | no move now | candidate `test/runtime_monitoring/` only after isolated runtime review |
| `test_production_upgrade.py` | untracked | standalone script shape | delayed-integration | no move now | keep `defer_until_tracked_peer_resolved` |
| `test_attack_demo.py` | untracked | `src.scanner` / `src.bsc_chain` | delayed-redteam | no move now | candidate `legacy/redteam/` only after separate redteam pass |
| `test_e2e_redteam.py` | untracked | poa-path + large e2e script body | delayed-redteam | no move now | do not mix with runtime or tracked review |
| `test_shadow_system.py` | untracked | `src.shadow_scanner` / `src.audit_report` (missing impl) | archive-shadow | no move now | pair-review with `start_shadow_scanner.py` only |
| `start_shadow_scanner.py` | untracked | `src.shadow_scanner` / `src.audit_report` (missing impl) | archive-shadow | no move now | pair-review with `test_shadow_system.py` only |

### Default next-pass rule
- 本轮之后，默认先做单独审查而不是继续 move：
  1. `shadow pair review`：`start_shadow_scanner.py` + `test_shadow_system.py`
  2. `runtime pair review`：`test_enhanced_monitor.py` + `test_proxy_analysis.py`
  3. `redteam pair review`：`test_attack_demo.py` + `test_e2e_redteam.py`
  4. `tracked hold review`：`test_e2e_simplified.py`
- 在上述审查完成前，不再从剩余 root residue 中默认抽取下一个 real move 对象

### 5-line parallel review closure
- 已按 `5` 并行完成只读审查：4 条 residue review 线 + 1 条 gateway runtime 复核线。
- 结论已坐实：
  - shadow pair：继续归入 `archive-shadow`，不进入运行链
  - runtime pair：继续归入 `delayed-runtime`，不进入当前 move 流
  - redteam pair：继续归入 `delayed-redteam`，不单文件硬搬
  - tracked hold：`test_e2e_simplified.py` 继续 `hold`
  - gateway runtime：未见 `2026-03-07T13:44:26.670Z` 之后的新 `session file repaired`
- 由此确认：当前尾部没有新的安全立即迁移对象；默认动作保持为“审查先于迁移”。
