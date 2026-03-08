# STATE.md

## 当前主线
P0 主线：A1 测试机 OpenClaw 与本机 122B 本地模型兼容性收口，并沉淀为后续多机部署模板。

## 当前状态
- 已确认 A1 测试机为容器 `openclaw-test`
- 已将 OpenClaw 默认模型绑定到本机 `127.0.0.1:1234` 暴露的 122B **MLX / vllm-mlx** OpenAI-compatible 服务
- 当前默认模型：`ollama/qwen3.5-122b-a10b-mlx-finetuned`
- 已完成底层 API 直连验证：A1 -> `host.docker.internal:1234` -> 122B MLX 服务 返回正常
- 已完成一轮长上下文读尾标验证：底层 122B 服务可正确返回 `DRAGON-122B-COMPAT-OK`
- 已完成 security audit 收口：从 `1 critical` 降到 `0 critical · 0 warn · 2 info`
- 已将 A1 配置调整为：
  - `agents.defaults.workspace = "/Users/v188/workspace-bsc-scanner"`
  - `agents.defaults.sandbox.mode = "all"`
  - `agents.defaults.sandbox.workspaceAccess = "rw"`
  - `tools.deny = ["group:web", "browser"]`
- 已补齐 A1 容器内 Docker CLI，并打通宿主 docker.sock 映射
- 已确认 A1 容器内直连 `http://host.docker.internal:1234/v1/chat/completions` 可正常返回 `SHORT-OK`
- 已确认此前 embedded agent 主 blocker 为 122B 路径上的上下文参数兼容，现已通过收敛 provider 参数解决
- 已确认此前 tool write/read-back 异常的主因不是模型也不是 write 工具本身，而是 Docker-outside-of-Docker 场景下 workspace 根路径不一致
- 已修复 A1 workspace 根：外层容器显式挂载宿主工作区 `/Users/v188/workspace-bsc-scanner`，并让 agent 默认 workspace 指向同一路径
- 已重新创建 sandbox 并验证新挂载：`/Users/v188/workspace-bscanner -> /workspace`（RW）
- 已完成最终闭环验证：`host_workspace_probe_2.txt` 已真实落盘到宿主工作区，并成功 read-back，返回 `HOST-WORKSPACE-PASS-2`

## 当前 blocker
- A1 + 122B 主线已基本收口，当前不再有基础链路 blocker
- 剩余工作转为模板沉淀、记录归档、以及后续多机部署复用

## 下一步
1. 将当前 A1 成功参数固化为可复用模板（provider / sandbox / workspace / docker 基线）
2. 把关键结论补充回 `memory/2026-03-09.md`
3. 仅提交本轮连续性文件，避免脏仓库误提交

## 本轮只应关注文件
- `STATE.md`
- `memory/2026-03-09.md`
