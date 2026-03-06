---
name: context-keeper
description: "在长任务、上下文膨胀、会话压缩前后维护外置工作记忆。适用于大型重构、并行执行、需要持续追踪 doing/done/decision/blocker 的项目。"
---

# Context Keeper

## 何时触发
- 长任务跨多个回合
- 出现上下文压缩风险
- 有多个并行工作流/提交/测试结果
- 需要在继续执行前快速恢复工作态

## 核心目标
把会话内状态外置到固定文件，减少重复汇报和压缩损耗。

## 固定文件
- `STATE.md`: 当前主线 / blocker / 下一步 / 最新 commit
- `TASKS_ACTIVE.md`: doing / done / dropped
- `DECISIONS.md`: 关键架构与流程决策
- `memory/YYYY-MM-DD.md`: 当天 durable memory

## 执行步骤
1. 任务开始前，读取 `STATE.md`、`TASKS_ACTIVE.md`、`DECISIONS.md`
2. 本轮完成后，更新 doing/done/blocker
3. 若有长期价值，追加到 `memory/YYYY-MM-DD.md`
4. 回复用户时只汇报“新增变化”，不重复完整历史

## 规则
- 不覆盖日记文件，只追加
- `DECISIONS.md` 只写稳定决策，不写临时噪音
- `TASKS_ACTIVE.md` 只保留当前有效任务
- 优先减少重复汇报，而不是增加解释长度
