# Colima Control Center V1 - 测试计划

## 目标
验证当前 FastAPI + 单文件前端方案是否已经开始实质性收口 5 个核心痛点。

## 测试范围
- `02_houduan/system_probe.py`
- `02_houduan/control_api.py`
- `03_qianduan/index.html`

## 用例
### 1. 状态接口
- `GET /api/status/overview`
- `GET /api/status/containers`
- `GET /api/status/storage`
- `GET /api/status/network`
- `GET /api/status/health`
- `GET /api/status/logs?name=<container>`

### 2. 控制接口
- `POST /api/control/container/start`
- `POST /api/control/container/stop`
- `POST /api/control/container/restart`
- `POST /api/control/acceptance/run`

### 3. 页面验收
- Dashboard 首屏状态卡加载
- Containers 页支持搜索 / 操作 / 日志查看
- Storage / Network / Health 页面可见
- 自动刷新开关可用

## 通过标准
- 接口可返回结构化 JSON
- omxl 探针可返回模型列表或结构化错误
- acceptance 可返回真实执行结果
- 前端能消费接口并展示关键状态
