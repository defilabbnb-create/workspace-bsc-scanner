---
name: refactor-executor
description: "执行大型重构时保持主线纯净、验证闭环、提交粒度清晰。适用于 orchestrator 收敛、兼容层迁移、分阶段重构和并行工作流接管。"
---

# Refactor Executor

## 目标
把大型重构拆成可验证、可提交、可恢复的短链路。

## 默认流程
1. 读取 `STATE.md` / `TASKS_ACTIVE.md` / `DECISIONS.md`
2. 明确本轮唯一主线（最多 3 个文件组）
3. 只改主线相关文件
4. 跑最小充分验证：
   - `py_compile`
   - import smoke
   - 相关 integration / script test
5. 只提交本轮相关文件
6. 更新状态文件

## 产出格式
- 本轮目标
- 实际改动文件
- 验证命令与结果
- 剩余风险
- commit hash

## 原则
- 主链路优先，低价值 UI 线不抢核心资源
- 兼容层允许存在，但必须明确它只是兼容层
- 避免新增空壳文件和无效抽象
- 若后台 agent 漂移，立即本地接管
