# Task-003 / houduan 开工说明

## 任务目标
实现 **FastAPI 采集与控制层**，让后端直接围绕以下 5 个核心痛点中的前 4 项展开落地：
1. 收口分散命令行检查
2. 替代手工执行检查命令
3. 建立统一健康总览的数据出口
4. 补齐低门槛可视操作

## 技术口径
- 框架：FastAPI
- 职责：执行 shell 命令、缓存状态、聚合结构化结果、暴露极简 REST API
- 安全边界：前端不得直接执行系统命令；所有控制动作统一走后端
- 动作分级：V1 只开放低风险操作；高风险操作仅保留接口定义或明确禁用

## 输入产物
- `00_xuqiu/colima-control-center-prd.md`
- `01_sheji/information-architecture.md`

## 期望输出
- `02_houduan/system_probe.py`
- `02_houduan/control_api.py`
- `02_houduan/status_schema.md`
- `02_houduan/task-003-report.md`

## 必做能力
### 1. 状态采集
统一采集以下对象：
- Colima 状态
- Docker context / daemon 状态
- 容器列表与资源摘要
- 存储占用摘要
- 网络与端口映射摘要
- omxl 健康状态
- acceptance 最近结果 / 手动执行结果

### 2. 状态缓存
- 对高频查询结果做短时缓存
- 提供最近刷新时间
- 避免页面频繁刷新导致系统命令过载

### 3. 错误降级
- 任一子系统失败时，返回结构化错误而不是让整页不可用
- 所有状态对象必须包含 `status / message / updated_at`

### 4. 控制能力（V1）
仅开放低风险操作：
- start container
- stop container
- restart container
- run acceptance
- refresh status

## 建议接口
- `GET /api/status/overview`
- `GET /api/status/containers`
- `GET /api/status/storage`
- `GET /api/status/network`
- `GET /api/status/health`
- `POST /api/control/container/start`
- `POST /api/control/container/stop`
- `POST /api/control/container/restart`
- `POST /api/control/acceptance/run`

## 数据输出要求
- JSON 结构稳定
- 字段命名统一
- 允许前端单文件 HTML 直接消费
- 所有接口都要能映射到对应痛点与页面模块

## 验收要点
- 能稳定返回 overview / containers / health 数据
- 容器控制动作能执行并返回结构化结果
- acceptance 可触发并返回结果
- 任一命令失败时，接口仍能优雅降级

## 回滚说明
- 删除本任务新增文件
- 停止暴露新增 API
- 恢复 task-003 前的目录状态
