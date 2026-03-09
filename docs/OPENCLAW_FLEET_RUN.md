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
```bash
bash scripts/run_openclaw_fleet_api.sh
```

可选环境变量：
- `OPENCLAW_FLEET_HOST`，默认 `127.0.0.1`
- `OPENCLAW_FLEET_PORT`，默认 `8765`
- `OPENCLAW_FLEET_PYTHON`，可显式指定 Python 解释器
- `OPENCLAW_FLEET_SERVER`，默认 `auto`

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

也可直接运行：
```bash
OPENCLAW_FLEET_API=http://127.0.0.1:8765 streamlit run src/openclaw_fleet_console.py --server.port 8510
```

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

## 当前能力
- 多机器 Status / Chat / Machines / Infra 页面
- 本机真实状态聚合
- 远端 best-effort 状态 / infra / 消息转发
- Colima 可视化与基本动作
- Alerting 汇总

## 闭环要求
若要实现远端真实消息转发成功态，目标机器也必须部署并运行 Fleet API。
