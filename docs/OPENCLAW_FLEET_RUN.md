# OpenClaw Fleet Console 启动说明

## API
```bash
bash scripts/run_openclaw_fleet_api.sh
```

可选环境变量：
- `OPENCLAW_FLEET_HOST`，默认 `127.0.0.1`
- `OPENCLAW_FLEET_PORT`，默认 `8765`
- `OPENCLAW_FLEET_PYTHON`，默认 `python3`

也可直接运行：
```bash
python3 -m src.openclaw_fleet_api --host 127.0.0.1 --port 8765
```

## Console
```bash
bash scripts/run_openclaw_fleet_console.sh
```

可选环境变量：
- `OPENCLAW_FLEET_API`，默认 `http://127.0.0.1:8765`
- `OPENCLAW_FLEET_STREAMLIT_PORT`，默认 `8510`
- `OPENCLAW_FLEET_STREAMLIT_BIN`，默认 `./venv/bin/streamlit`，不存在则回退系统 `streamlit`
- `OPENCLAW_FLEET_REFRESH`，默认 `20`

也可直接运行：
```bash
OPENCLAW_FLEET_API=http://127.0.0.1:8765 streamlit run src/openclaw_fleet_console.py --server.port 8510
```

## 当前能力
- 多机器 Status / Chat / Machines / Infra 页面
- 本机真实状态聚合
- 远端 best-effort 状态 / infra / 消息转发
- Colima 可视化与基本动作
- Alerting 汇总

## 闭环要求
若要实现远端真实消息转发成功态，目标机器也必须部署并运行 Fleet API。
