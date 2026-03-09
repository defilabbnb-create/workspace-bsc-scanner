# STATE.md

## 当前主线
P0 主线：multi-agent-pinyin 并行 manifest 调度闭环收口，清理 demo 漂移产物并做精准提交。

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
- `deployment/multi-agent-pinyin` 已完成并行 manifest 主链：全 worker session-reset、`tasks[] + deps + parallel_groups`、`houduan + qianduan` 并行、`ceshi` 后置验收
- `bash deployment/multi-agent-pinyin/scripts/zongkong_dispatch.sh demo` 已通过
- `bash deployment/multi-agent-pinyin/scripts/demo_accept.sh` 已通过，结果：`[acceptance] demo-project minimum loop PASS`
- 已提交主链改造：`a86bdbff feat: add parallel manifest demo flow`

## 当前 blocker
- 主链已打通，无功能 blocker
- 剩余为 demo 漂移产物收口：异常目录 `deployment/multi-agent-pinyin/projects/demo-project/01_shezi/` 与 rerun 产物修改需要决定是否纳入版本控制

## 下一步
1. 删除异常目录 `01_shezi/`
2. 复核 rerun 产物是否保留
3. 仅提交本轮收口相关文件，避免脏仓库误提交

## 本轮只应关注文件
- `STATE.md`
- `deployment/multi-agent-pinyin/projects/demo-project/01_shezi/`
- `deployment/multi-agent-pinyin/projects/demo-project/01_sheji/login-flow.md`
- `deployment/multi-agent-pinyin/projects/demo-project/02_houduan/login_api.py`
- `deployment/multi-agent-pinyin/projects/demo-project/02_houduan/task-001-report.md`
- `deployment/multi-agent-pinyin/projects/demo-project/03_qianduan/login_page.html`
- `deployment/multi-agent-pinyin/projects/demo-project/03_qianduan/task-001-report.md`
- `deployment/multi-agent-pinyin/projects/demo-project/04_ceshi/task-001-test-report.md`
- `deployment/multi-agent-pinyin/projects/demo-project/06_jueding/task-001-plan.md`
