# Cleanup Execution Plan

Fast-track classification for reducing audit noise. Four buckets: direct delete, move to legacy, disconnect first, keep core.

## Bucket 1: Direct Delete (zero refs, safe removal)

### Root-level zero-ref scripts
- `analyze_datasets.py`
- `auto_code_executor.py`
- `auto_code_executor_cached.py`
- `bot_service.py`
- `bot_service_122b.py`
- `bot_service_code.py`
- `expand_vulnerability_db.py`
- `integrate_monitor_optimizations.py`
- `integrate_optimizations.py`

### Finetune zero-ref scripts
- `finetune/collect_examples.py`
- `finetune/continuous_scraper.py`
- `finetune/download_fc_datasets.py`
- `finetune/gen_training_data.py`
- `finetune/scrape_and_train.py`
- `finetune/test_122b_stage1.py`

### Finetune archived scripts (entire subtrees)
- `finetune/scripts/archived/` (all subdirs: analysis, cleaning, conversion, generation)

### Finetune plan_b conversion tools
- `finetune/data/plan_b/sharegpt/shareGPT/*.py`
- `finetune/data/plan_b/sharegpt/sharegpt_jsonl/tools/*.py`

### Finetune examples (reference patterns, not active)
- `finetune/examples/httpx-patterns/`
- `finetune/examples/mythril-modules/`
- `finetune/examples/slither-detectors/`
- `finetune/examples/web3py-patterns/`

### Finetune active scripts (zero-ref, training complete)
- `finetune/scripts/analyze_dataset_quality.py`
- `finetune/scripts/analyze_stage_training.py`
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

**Total: ~80 files for direct deletion**

---

## Bucket 2: Move to Legacy (isolate from main path)

### Legacy UI (0-1 refs, not core dashboard)
- `src/attack_dashboard.py` → `legacy/ui/`
- `src/professional_dashboard.py` → `legacy/ui/`
- `src/dashboard_common.py` → `legacy/ui/` (only refs are above two)

### Offensive modules (already in src/offensive/, confirm isolation)
- `src/offensive/` — already isolated, verify no core imports
- `src/offensive_monitor.py` → `legacy/offensive/`
- `src/telegram_sniper.py` → `legacy/offensive/`

**Total: ~5 files + 1 directory verification**

---

## Bucket 3: Disconnect References First

### Referenced but non-core (need import audit before move/delete)

#### Integration/optimization helpers (refs from integrate_*.py which are themselves zero-ref)
- `src/cache_manager.py` — ref by integrate_optimizations.py (zero-ref root)
- `src/code_fingerprint.py` — ref by integrate_monitor_optimizations.py (zero-ref root)
- `src/parallel_decompiler.py` — ref by integrate_monitor_optimizations.py
- `src/redundant_monitor.py` — ref by integrate_monitor_optimizations.py
- `src/risk_prescorer.py` — ref by integrate_monitor_optimizations.py
- `src/tiered_analyzer.py` — ref by integrate_monitor_optimizations.py
- `src/distributed_scanner.py` — ref by integrate_optimizations.py
- `src/enhanced_poa_generator.py` — ref by integrate_optimizations.py
- `src/ml_risk_scorer.py` — ref by integrate_optimizations.py
- `src/slither_integration.py` — ref by integrate_optimizations.py + static_agent.py
- `src/smart_alerter.py` — ref by integrate_optimizations.py

**Action**: Once integrate_*.py deleted (Bucket 1), re-audit these. Most will become zero-ref.

#### Test-only refs (safe to move after test audit)
- `src/ai_auditor.py` — ref by tests/test_scanner.py
- `src/audit_report.py` — ref by start_shadow_scanner.py, test_shadow_system.py
- `src/shadow_scanner.py` — ref by start_shadow_scanner.py, test_shadow_system.py
- `src/cloud_intelligence.py` — ref by test_hybrid_kb.py
- `src/hybrid_vulnerability_kb.py` — ref by test_hybrid_kb.py
- `src/llm_analyzer.py` — ref by scripts/test_llm_analyzer.py
- `src/poa_generator.py` — ref by test_poa_generator.py
- `src/vulnerability_kb_v2.py` — ref by test_kb_v2.py + expand_vulnerability_db.py (zero-ref)

#### Batch scanner (ref by scan.py + dashboard_enhanced)
- `src/batch_scanner.py` — verify scan.py usage, may be legacy

#### Chain modules (v1 vs v2)
- `src/bsc_chain.py` — refs from monitor, shadow_scanner, tests
- `src/bsc_chain_v2.py` — refs from planning_agent, test_integration
- **Action**: Determine if v2 supersedes v1, migrate refs if needed

#### Config split
- `src/config.py` — refs from ai_auditor, api, bsc_chain, db
- `src/config_v2.py` — zero-ref (untracked file)
- **Action**: Audit if v2 is unused or incomplete migration

#### Assistant/bot modules
- `src/enhanced_assistant.py` — ref by bot_service_122b.py (zero-ref), test_automation.py
- `src/assistant_122b.py` — ref by universal_router
- `src/ultimate_agent.py` — ref by enhanced_assistant

#### Async/dapp analysis
- `src/async_analyzer.py` — ref by monitor.py, test files
- `src/dapp_analyzer.py` — ref by async_analyzer, enhanced_poa_generator, tests
- `src/dapp_specialist.py` — ref by async_analyzer

#### Routers/clients
- `src/model_router.py` — ref by test_router.py, unified_client
- `src/unified_client.py` — ref by test_router, audit_report, poa_generator, tests
- `src/universal_router.py` — ref by assistant_122b, enhanced_assistant

#### Vulnerability DBs
- `src/comprehensive_vulnerability_db.py` — ref by expand_vulnerability_db.py (zero-ref)
- `src/vulnerability_database.py` — ref by main.py

#### Other
- `src/base_agent.py` — ref by master_orchestrator
- `src/memory_optimizer.py` — ref by scripts/monitor_memory.py, optimize_memory.py
- `src/report.py` — ref by scan.py, test_e2e, test_scanner
- `src/static_analyzer.py` — ref by test_llm_analyzer, static_agent, shadow_scanner, tests
- `src/telegram_pusher.py` — ref by offensive_monitor, scanner, smart_alerter
- `src/test_environment.py` — ref by scripts/setup_testnet.py
- `src/validator.py` — ref by poa_agent, enhanced_poa_generator, test_e2e_redteam
- `src/smart_matcher_v2.py` — ref by test_kb_v2
- `src/multi_level_features.py` — ref by smart_matcher_v2, test_kb_v2
- `src/optimized_prompts_v2.py` — ref by enhanced_assistant
- `src/scan_optimizer.py` — ref by scripts/elite_daemon.py
- `src/db_optimizer.py` — ref by scripts/db_daemon.py

**Total: ~45 files requiring reference audit**

---

## Bucket 4: Keep Core (confirmed mainline)

### Core agents
- `src/agents/ai_agent.py`
- `src/agents/bytecode_agent.py`
- `src/agents/dapp_agent.py`
- `src/agents/planning_agent.py`
- `src/agents/poa_agent.py`
- `src/agents/static_agent.py`
- `src/agents/synthesis_agent.py`

### Core orchestration
- `src/orchestrator/master_orchestrator.py`
- `src/scanner.py`
- `src/monitor.py`
- `src/historical_scanner.py`

### Core infrastructure
- `src/db.py`
- `src/networks.py`
- `src/dapp_classifier.py`

### Core UI
- `src/dashboard.py`
- `src/dashboard_enhanced.py`

### Core pages
- `pages/batch_import.py`
- `pages/batch_scan.py`

### Core scripts
- `scripts/hourly_contract_analyzer.py`
- `scripts/project_focus_audit.py`
- `scripts/project_self_check.py`

**Total: 22 files confirmed core**

---

## Execution Order

1. **Phase 1**: Delete Bucket 1 (zero-ref, ~80 files)
2. **Phase 2**: Move Bucket 2 to legacy/ (5 files + verify offensive/)
3. **Phase 3**: Audit Bucket 3 after Phase 1 deletions, reclassify into delete/move/keep
4. **Phase 4**: Final verification that Bucket 4 remains clean

## Expected Impact

- **Immediate noise reduction**: ~85 files removed or isolated
- **Audit surface**: Reduced by ~40% for core path analysis
- **Next step**: After Phase 1-2, re-run reference check on Bucket 3 to finalize
