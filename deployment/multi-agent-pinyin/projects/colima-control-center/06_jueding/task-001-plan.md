# Colima Control Center - 任务拆解与派发计划

## 推荐派发顺序
chanpin -> sheji -> (houduan + qianduan 并行) -> ceshi

## 总体说明
本项目采用：
- 产品负责需求拆解与任务定义
- 宿主机总控负责结构化路由与派发
- 设计先产出信息架构与页面草图
- 后端与前端并行开发
- 测试最后做闭环验收

本轮任务的主线只有一个：
**围绕 5 个核心修复目标完成 Colima Web UI 控制中心落地。**

---

## 5 个核心修复目标
1. 收口分散命令行检查
2. 替代手工执行 `colima / docker / acceptance / curl`
3. 建立统一健康总览 Dashboard
4. 补齐低门槛可视操作
5. 升级为真正的运维控制台体验

---

## Task-001 / chanpin
### 目标
完成 Colima Control Center V1 的正式 PRD、功能边界、任务拆解与验收标准，并把全部任务明确绑定到 5 个核心修复目标。

### 输入
- `00_xuqiu/colima-control-center-prd.md`

### 输出
- `06_jueding/task-001-plan.md`
- `07_shigu/task-001-chanpin-report.md`

### 关键点
- 明确 V1 / V2 / V3 边界
- 明确哪些操作前端可做，哪些要后置
- 明确验收标准
- 确保所有任务都围绕 5 个核心修复目标展开

---

## Task-002 / sheji
### 目标
完成 Colima Control Center 的 UI 信息架构、页面布局方案与高颜值暗黑控制台设计稿说明，直接服务于 5 个核心修复目标。

### 输入
- `00_xuqiu/colima-control-center-prd.md`

### 输出
- `01_sheji/information-architecture.md`
- `01_sheji/ui-wireframe.md`
- `01_sheji/design-tokens.md`
- `07_shigu/task-002-sheji-report.md`

### 关键点
- 首页必须形成控制台风格
- 卡片式布局优先
- 状态颜色明确
- 支持桌面端优先、移动端次优
- 页面结构必须明确对应 5 个核心修复目标

---

## Task-003 / houduan
### 目标
实现基于 FastAPI 的采集与控制 API，让后端任务直接围绕“修复 5 个核心痛点”展开：收口分散命令、替代手工检查、建立统一状态出口、补齐低门槛操作能力。

### 输入
- `00_xuqiu/colima-control-center-prd.md`
- `01_sheji/information-architecture.md`

### 输出
- `02_houduan/system_probe.py`
- `02_houduan/control_api.py`
- `02_houduan/status_schema.md`
- `02_houduan/task-003-report.md`

### 关键点
- 使用 FastAPI 提供统一 REST API
- 统一封装只读采集函数
- 统一封装低风险控制动作
- 做状态缓存、超时控制、错误降级
- 危险动作留接口定义，不默认开放
- 输出结构要稳定，供前端单文件 HTML 直接消费
- 后端任务必须明确映射 5 个核心修复目标中的前 4 项

### 建议接口
- `GET /api/status/overview`
- `GET /api/status/containers`
- `GET /api/status/storage`
- `GET /api/status/network`
- `GET /api/status/health`
- `POST /api/control/container/start`
- `POST /api/control/container/stop`
- `POST /api/control/container/restart`
- `POST /api/control/acceptance/run`

---

## Task-004 / qianduan
### 目标
实现基于单文件 HTML 的现代化轻量前端，用 Vue 3 + Tailwind CSS + ECharts 直接围绕“修复这 5 个痛点”落地页面、交互与可视化。

### 输入
- `00_xuqiu/colima-control-center-prd.md`
- `01_sheji/ui-wireframe.md`
- `01_sheji/design-tokens.md`
- `02_houduan/status_schema.md`

### 输出
- `03_qianduan/index.html`
- `03_qianduan/components.md`
- `03_qianduan/task-004-report.md`

### 关键点
- 使用 Vue 3（CDN）承载局部状态与交互
- 使用 Tailwind CSS（CDN）实现暗黑控制台风格
- 使用 ECharts 展示资源与异常趋势
- 首页必须可快速看全局健康
- 容器卡片支持操作按钮
- 支持手动刷新和自动轮询
- 异常高亮明确
- 前端任务必须逐项对应 5 个核心修复目标

### 页面建议
- Dashboard
- Containers
- Storage
- Network
- Health
- Logs（可选）

---

## Task-005 / ceshi
### 目标
完成 Colima Control Center V1 的功能验证与 UI 验收，重点验证是否真正收口了 5 个核心修复目标。

### 输入
- `02_houduan/*`
- `03_qianduan/*`

### 输出
- `04_ceshi/test-plan.md`
- `04_ceshi/test-report.md`
- `07_shigu/task-005-ceshi-report.md`

### 核心验收项
1. 能显示 Colima 状态
2. 能显示 Docker context 与资源概览
3. 能显示全部 worker 状态
4. 能显示 omxl 健康状态
5. 单容器启动/停止/重启按钮可用
6. acceptance 可执行并反馈结果
7. UI 视觉层级清晰
8. 自动刷新可用
9. 5 个核心修复目标均有对应页面/接口/交互落点

---

## 推荐执行模式
### 第一阶段
- chanpin 输出正式计划
- sheji 输出信息架构与视觉方案

### 第二阶段
- houduan / qianduan 并行推进

### 第三阶段
- ceshi 做闭环验收

---

## 风险提示
- 前端控制动作必须走后端控制层，不能前端直接执行系统命令
- 危险动作（删除容器 / restart colima / prune）不能在 V1 默认开放
- 数据源来自本机命令，必须做好超时、错误兜底与状态降级

---

## 验收门
最终以以下闭环为准：
- 页面可用
- 数据可刷新
- 低风险控制动作可执行
- omxl 健康可见
- acceptance 可回显结果
- 5 个核心修复目标得到实质性收口
