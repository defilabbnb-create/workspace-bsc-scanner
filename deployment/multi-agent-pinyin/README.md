# 多角色拼音版部署说明

## 目录说明
- `docker-compose.yml`：五个 worker 的初版编排
- `Dockerfile`：`openclaw-worker` 镜像定义
- `docker/entrypoint.sh`：容器启动入口
- `scripts/init.sh`：初始化 state 与 gateway token
- `scripts/build.sh`：构建镜像（`docker build -t openclaw-worker:latest .`）
- `scripts/up.sh`：启动容器
- `scripts/check.sh`：查看状态与关键日志
- `scripts/demo_flow.sh`：运行 demo-project 最小角色闭环（现已支持多任务 manifest + 依赖并行）
- `scripts/demo_accept.sh`：检查 demo-project 最小验收结果
- `scripts/zongkong_dispatch.sh`：宿主机总控入口（status/demo/accept/logs/route）
- `scripts/read_routing.py`：读取宿主机生成的路由单与并行分组
- `vendor/openclaw/`：从宿主机复制的 OpenClaw 运行时，用于离线构建镜像
- `config/<role>/openclaw.json`：每个角色独立配置
- `prompts/prompt-*.md`：每个角色独立系统提示词
- `projects/demo-project/`：示例项目目录

## 角色命名
- `chanpin`：产品经理
- `sheji`：设计
- `houduan`：后端
- `qianduan`：前端
- `ceshi`：测试

## 配置基线
当前 worker 默认直接复用宿主机 **oMLX / omxl** 的 OpenAI-compatible 链路：
- provider 名：`omxl`
- `baseUrl`: `http://host.docker.internal:8000/v1`
- `apiKey`: `3317`
- model: `Qwen3.5-122B-A10B-MLX-9bit-finetuned`
- `authHeader: true`
- `injectNumCtxForOpenAICompat: false`

说明：宿主机当前本地模型服务基线已收敛为 **omxl-only**；不再把 Ollama / MLX 本地端口当作默认依赖。

## A1 当前运行策略
由于容器内 docker client 与宿主机 daemon 存在 API 版本差异，当前 worker 先采用：
- **A1 主框架保留**
- **sandbox.mode = off**

这样可以先把：
- 角色提示词
- session
- workspace
- tool 调用
- 调度链

全部跑通，不被 sandbox API 兼容问题阻塞。
后续如果需要，再单独升级容器内 docker client 或切换另一种沙箱策略。

## demo 状态更新策略
当前 demo 闭环里，`task-001.json` 的状态更新由**宿主机脚本**统一回填，不再要求 `worker-chanpin` 直接修改该 JSON。
这样可以避免 PM 角色在结构化状态文件写回上出现偶发失败，同时保持：
- `chanpin` 负责计划、拆解、路由单
- 宿主机总控负责状态推进与派发
- 其他 worker 只关注各自产物

## 路由单机制
当前 demo 已升级为 **多任务 manifest + deps**：
1. `chanpin` 先生成 `01_sheji/login-flow.md` 与 `06_jueding/task-001-plan.md`
2. 宿主机根据计划文档生成 `06_jueding/task-routing.json`
3. `task-routing.json` 内部包含 `tasks[] / deps / execution_mode`
4. 宿主机用 `read_routing.py` 解析并输出 `parallel_groups`
5. 宿主机按依赖关系并行/串行派发 worker

当前示例分组为：
- 第 1 组并行：`houduan` + `qianduan`
- 第 2 组后置：`ceshi`

这样可以避开 `chanpin` 对结构化 JSON 写入不稳定的问题，同时让主链从“单任务顺序脚本”升级到“最小可编排并行闭环”。

## session 隔离策略
`demo_flow.sh` 当前为**所有 worker**统一执行：
- 注入独立 `--session-id`
- 派发前清空 `/state/agents/main/sessions/` 历史 session 文件

这样可以避免复用历史脏 session，不再只针对 `worker-chanpin`，而是把 400 风险一起下沉到统一调度层处理。

## 宿主机总控入口
使用：
- `bash scripts/zongkong_dispatch.sh status`
- `bash scripts/zongkong_dispatch.sh demo`
- `bash scripts/zongkong_dispatch.sh accept`
- `bash scripts/zongkong_dispatch.sh logs`
- `bash scripts/zongkong_dispatch.sh route`

当前它已经把“宿主机总控 -> manifest 路由单 -> 并行派发 -> 验收”统一到单点。

## 推荐执行顺序
1. 初始化目录与 token：`bash scripts/init.sh`
2. 确认宿主机 oMLX 可访问：`curl http://127.0.0.1:8000/v1/models -H 'Authorization: Bearer 3317'`
3. 构建镜像：`bash scripts/build.sh`
4. 启动：`bash scripts/up.sh`
5. 基础检查：`bash scripts/check.sh`
6. 查看状态：`bash scripts/zongkong_dispatch.sh status`
7. 跑 demo 闭环：`bash scripts/zongkong_dispatch.sh demo`
8. 查看路由单：`bash scripts/zongkong_dispatch.sh route`
9. 跑 demo 验收：`bash scripts/zongkong_dispatch.sh accept`

## 手工验收建议
- `docker compose ps`
- `docker logs worker-chanpin`
- `docker logs worker-houduan`
- `docker logs worker-qianduan`
- `docker logs worker-ceshi`

## 下一步
当前版本已把“角色容器可独立启动 + 配置隔离 + 本地模型连通 + 多任务 manifest + 并行派发”打到同一条主链。
后续再接入：
- 宿主机总控 → `worker-chanpin` 的真实需求派单
- `chanpin` 生成多任务、多角色计划文档
- 宿主机按计划文档生成结构化路由单
- 宿主机按路由单进行更细粒度并行/串行混合调度
- 最小项目闭环脚本继续抽象成可复用 orchestrator

## 必须遵守
- 只有宿主机持有外部 channel token
- 所有 worker 独立 state / port / auth token
- Git 管长期记忆，任务运行态不要只放 Git
- 测试不过不准进入上线链路
