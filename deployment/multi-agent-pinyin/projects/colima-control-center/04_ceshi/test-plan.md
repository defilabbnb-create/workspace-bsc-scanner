# Colima Control Center V1 - 测试计划

## 目标
验证当前 FastAPI + 单文件前端方案是否已经开始实质性收口 5 个核心痛点，并让 `ceshi` 输出可回流给 `chanpin` 的结构化验收结果。

## 测试范围
- `02_houduan/system_probe.py`
- `02_houduan/control_api.py`
- `03_qianduan/index.html`

## 测试阶段
### Task-008A - 验收准备
- 固化接口验收清单
- 固化页面验收清单
- 固化控制动作验收清单
- 固化日志 / alerts / acceptance 清单
- 输出 `07_shigu/task-008A-ceshi-prep-report.md`

### Task-008B - 浏览器级联调验收
- 对后端接口做联调验收
- 对前端页面做浏览器级验收
- 对控制动作、日志链路、acceptance 链路做闭环验证
- 输出 `04_ceshi/test-report.md`
- 输出 `07_shigu/task-008-ceshi-report.md`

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
- `POST /api/control/refresh`

### 3. 页面验收
- Dashboard 首屏状态卡加载
- Alerts 卡片可见且错误状态可高亮
- Containers 页支持搜索 / 操作 / 日志查看
- Storage / Network / Health 页面可见
- 自动刷新开关可用
- Empty / Error / Loading 状态可见

## 通过标准
- 接口可返回结构化 JSON
- omxl 探针可返回模型列表或结构化错误
- acceptance 可返回真实执行结果
- 前端能消费接口并展示关键状态
- 控制动作有明确成功 / 失败反馈
- 日志链路可读

## 缺陷分诊输出模板（ceshi -> chanpin）
若验收失败，必须输出：
- `defect_id`
- `source_task`
- `severity`（P0 / P1 / P2）
- `owner_role`
- `summary`
- `repro_steps`
- `expected`
- `actual`
- `blocking`
- `recommended_redispatch`

## 回流规则
- `task-008A` 失败：标记 `failed_in_verification`，由 `chanpin` 创建新的测试准备任务（如 `task-008C`）
- `task-008B` 失败：输出结构化 defects，并由 `chanpin` 回流到 `houduan` / `qianduan` repair task
- repair task 完成后，原测试任务状态进入 `ready_for_retest`
