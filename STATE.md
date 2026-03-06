# STATE.md

## 当前主线
P0 主线：BSC Scanner 架构收敛到真实主路径：
`scanner.py -> MasterOrchestrator -> agents/* -> synthesis -> db/dashboard`

## 当前状态
- orchestrator capability / fallback matrix 已完成
- report schema 收敛已完成并验证通过
- 当前功能验证通过：`./venv/bin/python tests/test_integration.py` = `5/5 通过`

## 本轮相关提交
- `95221ac` refactor: converge scanner main path and web3 dashboard compatibility
- `d47a38b` refactor: consolidate dashboard shared UI helpers
- `9d05fce` fix: restore source provider fallback and remove default API key
- `f4ef571` perf: add hot path cache to PlanningAgent (369x speedup)
- `825697f` feat: add orchestrator capability fallback matrix

## 当前 blocker
- 无核心代码 blocker
- 当前主要问题是仓库噪音很大，`git status` 含大量无关历史文件，必须精准提交

## 下一步
1. 精准提交本轮 dashboard 收敛相关文件
2. 每轮自动执行 `project_self_check.py` + `project_focus_audit.py`
3. 继续收敛 `dashboard.py / db.py` 的展示与统计字段
4. 视需要再引入 `context-keeper / repo-hygiene / refactor-executor` skills

## 本轮只应关注文件
- `src/scanner.py`
- `src/db.py`
- `src/dashboard_enhanced.py`
- `src/agents/planning_agent.py`
- `src/orchestrator/master_orchestrator.py`
- `src/agents/synthesis_agent.py`
