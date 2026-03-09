# 多角色拼音版部署说明

## 目录说明
- `docker-compose.yml`：五个 worker 的初版编排
- `Dockerfile`：`openclaw-worker` 镜像定义
- `docker/entrypoint.sh`：容器启动入口
- `scripts/init.sh`：初始化 state 与 gateway token
- `scripts/build.sh`：构建镜像（`docker build -t openclaw-worker:latest .`）
- `scripts/up.sh`：启动容器
- `scripts/check.sh`：查看状态与关键日志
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
当前 worker 默认直接复用之前 A1 容器验证通过的本地模型链路：
- provider 名：`ollama`
- `baseUrl`: `http://host.docker.internal:8000/v1`
- `apiKey`: `3317`
- model: `Qwen3.5-122B-A10B-MLX-9bit-finetuned`
- `authHeader: true`
- `injectNumCtxForOpenAICompat: false`

这样做的目的：减少 provider 命名与兼容层漂移，直接沿用已经通过 smoke/test/压测验证的那套配置。

## A1 运行要求
A1 是 embedded agent 路线，worker 容器内必须满足：
- 容器里有 `docker` 命令
- 挂载宿主机 `/var/run/docker.sock`
- OpenClaw sandbox 可以正常起子沙箱

当前 `Dockerfile` 与 `docker-compose.yml` 已按这个要求调整。

## 推荐执行顺序
1. 初始化目录与 token：`bash scripts/init.sh`
2. 确认宿主机 oMLX 可访问：`curl http://127.0.0.1:8000/v1/models -H 'Authorization: Bearer 3317'`
3. 构建镜像：`bash scripts/build.sh`
4. 启动：`bash scripts/up.sh`
5. 验收：`bash scripts/check.sh`

## 手工验收建议
- `docker compose ps`
- `docker logs worker-chanpin`
- `docker logs worker-houduan`
- `docker logs worker-qianduan`
- `docker logs worker-ceshi`

## 下一步
当前版本先解决“角色容器可独立启动 + 配置隔离 + 本地模型连通 + A1 sandbox 可执行”。
后续再接入：
- 宿主机总控 → `worker-chanpin` 的派单
- `worker-chanpin` → `worker-houduan/qianduan/ceshi` 的任务分发
- 最小项目闭环脚本

## 必须遵守
- 只有宿主机持有外部 channel token
- 所有 worker 独立 state / port / auth token
- Git 管长期记忆，任务运行态不要只放 Git
- 测试不过不准进入上线链路
