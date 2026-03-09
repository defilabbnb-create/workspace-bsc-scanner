# OpenClaw Fleet Console 启动说明

## 运行时选择规则
### API
`bash scripts/run_openclaw_fleet_api.sh` 会按顺序尝试：
1. `OPENCLAW_FLEET_PYTHON`
2. `./venv/bin/python`
3. `python3`
4. `python`

并自动检查该解释器是否具备：
- `flask`
- `requests`

服务器模式：
- `OPENCLAW_FLEET_SERVER=auto`：优先 `uvicorn`，否则回退 `flask`
- `OPENCLAW_FLEET_SERVER=uvicorn`
- `OPENCLAW_FLEET_SERVER=flask`

当前环境已确认：
- `./venv/bin/python` **没有 Flask**
- 系统 `python3` **有 Flask 3.1.3**
- 系统 `python3` **有 uvicorn**

所以默认会自动回退到系统 `python3`，并优先使用 `uvicorn`。

### Console
`bash scripts/run_openclaw_fleet_console.sh` 会按顺序尝试：
1. `OPENCLAW_FLEET_STREAMLIT_BIN`
2. `./venv/bin/streamlit`
3. `streamlit`

## API 启动
### Host / local-main
```bash
bash scripts/run_openclaw_fleet_api_local.sh
```

### A1 Test Machine API
```bash
bash scripts/run_openclaw_fleet_api_a1.sh
```

### Generic
```bash
bash scripts/run_openclaw_fleet_api.sh
```

可选环境变量：
- `OPENCLAW_FLEET_HOST`，默认 `127.0.0.1`
- `OPENCLAW_FLEET_PORT`，默认 `8765`
- `OPENCLAW_FLEET_PYTHON`，可显式指定 Python 解释器
- `OPENCLAW_FLEET_SERVER`，默认 `auto`
- `OPENCLAW_FLEET_MACHINE_ID`
- `OPENCLAW_FLEET_MACHINE_NAME`
- `OPENCLAW_FLEET_MACHINE_ROLE`
- `OPENCLAW_FLEET_MACHINE_OWNER`
- `OPENCLAW_FLEET_MACHINE_TAGS`
- `OPENCLAW_FLEET_GATEWAY_URL`
- `OPENCLAW_FLEET_DASHBOARD_URL`
- `OPENCLAW_FLEET_PROVIDER_BASE_URL`
- `OPENCLAW_FLEET_PROVIDER_MODEL`

也可直接运行：
```bash
python3 -m src.openclaw_fleet_api --host 127.0.0.1 --port 8765 --server auto
```

## Console 启动
```bash
bash scripts/run_openclaw_fleet_console.sh
```

可选环境变量：
- `OPENCLAW_FLEET_API`，默认 `http://127.0.0.1:8765`
- `OPENCLAW_FLEET_STREAMLIT_PORT`，默认 `8510`
- `OPENCLAW_FLEET_STREAMLIT_BIN`，可显式指定 streamlit 可执行文件
- `OPENCLAW_FLEET_REFRESH`，默认 `20`

## 健康检查
当前环境下，命令行 HTTP 请求如果继承系统代理，可能会导致本机 loopback 请求异常。

使用下面脚本可强制禁用代理并检查 Fleet API：
```bash
bash scripts/check_openclaw_fleet_api.sh
```

也可指定 URL：
```bash
bash scripts/check_openclaw_fleet_api.sh http://127.0.0.1:8765/api/fleet/machines
```

## 网页版 / API 自动化回归
可直接运行一套覆盖 Console + API 关键主链路的自动化回归：
```bash
python3 scripts/test_openclaw_fleet_web.py
```

可选参数：
```bash
python3 scripts/test_openclaw_fleet_web.py \
  --api-base http://127.0.0.1:8765 \
  --console-url http://127.0.0.1:8510 \
  --timeout 8
```

当前回归覆盖：
- Console 首页可达
- `/api/fleet/health`
- `/api/fleet/machines`
- `/api/fleet/summary`
- 每台机器的 detail / agents / sessions / messages
- 本地与远端转发消息发送
- 每台机器 Colima 基础设施状态接口

## 真页面交互回归
如果本机已有 Node.js + Playwright，可继续执行真页面点击/发送回归：
```bash
python3 scripts/test_openclaw_fleet_ui_clicks.py
```

可选参数：
```bash
python3 scripts/test_openclaw_fleet_ui_clicks.py \
  --url http://127.0.0.1:8510 \
  --machine "A1 Test Machine" \
  --marker "ui-click-regression-marker"
```

当前交互回归覆盖：
- 打开 Console 首页
- 切换到聊天面板
- 选择目标机器
- 发送一条真实消息
- 验证消息出现在页面中
- 切换到基础设施页
- 切换回状态总览页

## 正式反代 / 域名
生成 nginx 反代配置：
```bash
bash scripts/render_openclaw_fleet_nginx.sh
```

可选环境变量：
- `OPENCLAW_FLEET_DOMAIN`
- `OPENCLAW_FLEET_NGINX_FILE`
- `OPENCLAW_FLEET_HOST`
- `OPENCLAW_FLEET_PORT`
- `OPENCLAW_FLEET_STREAMLIT_PORT`

远端 bootstrap 也会同时生成 nginx 示例：
```bash
bash scripts/bootstrap_openclaw_fleet_remote.sh
```

## 当前能力
- 多机器 Status / Chat / Machines / Infra 页面
- 本机真实状态聚合
- 远端 API no-proxy 轮询
- a1-test 已可被 host 真实状态拉取
- Colima 可视化与基本动作
- Alerting 汇总
- 正式反代配置模板

## 当前剩余限制
- a1-test / a2-test 当前属于 simulated + shared-host 模式，仅用于本机多实例联调
- host -> a1-test 聊天转发已完成，`mode=remote-forward` 已实测通过
- 真正独立多机验证仍需迁移到独立物理机或独立虚拟机
