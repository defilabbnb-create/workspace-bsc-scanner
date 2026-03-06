# STATE.md

## 当前主线
P0 主线：BSC Scanner 风险检测与批量扫描能力增强：
`monitor/scanner -> MasterOrchestrator -> agents/* -> synthesis -> batch export`

## 当前状态
- 已完成高优先级上下文透传：`master_orchestrator.py -> synthesis_agent.py`
- 已完成 PoA 从攻击代码模板切换为本地安全复现 Foundry 模板
- 已完成静态分析规则扩展：重入、闪电贷、价格操纵、低级调用等
- 已完成 honeypot 检测增强：mint/timelock/high-tax/approval trap
- 已完成批量扫描器重构：进度追踪、断点续传、实时导出、Markdown 汇总
- 待验证：相关链路导入/语法/最小集成测试

## 当前 blocker
- 仓库噪音极大，存在大量历史文件、日志、训练数据、报告，必须精准提交
- Foundry/Anvil 本地验证链路已打通，但仍需真实高危样本端到端验证
- RPC 需要深度测试并发率与稳定性，并将最佳候选写入配置/文档

## 下一步
1. 仅验证并提交本轮主线文件
2. 运行最小测试/导入检查，确认无语法回归
3. 生成精确进度清单（已完成/进行中/未完成）
4. 提交后再决定是否继续做 Redis/Echidna/分布式扫描收尾

## 本轮只应关注文件
- `src/orchestrator/master_orchestrator.py`
- `src/agents/synthesis_agent.py`
- `src/agents/poa_agent.py`
- `src/static_analyzer.py`
- `src/honeypot.py`
- `src/batch_scanner.py`
- `src/ai_auditor.py`
