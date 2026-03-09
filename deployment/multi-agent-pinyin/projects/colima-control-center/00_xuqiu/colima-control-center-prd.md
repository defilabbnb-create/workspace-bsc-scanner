# Colima Control Center - 产品需求文档（PRD V1）

## 1. 项目目标
构建一个面向本机开发环境的 **Colima Web UI 监控与控制系统**，统一可视化展示并适度操控以下对象：

- Colima VM 运行状态
- Docker context / daemon 状态
- Docker 容器运行状态与资源占用
- Docker 镜像、磁盘占用、网络与端口映射
- OpenClaw worker 容器健康状态
- 宿主机 `oMLX / omxl` 服务健康状态
- 项目验收链路状态（如 `multi-agent-pinyin` acceptance）

核心目标：
**把“宿主机 omxl 模型层 + Colima Docker 编排层 + worker 容器层”收敛成一个高可读、高可控、高颜值的控制中心。**

---

## 2. 运行背景
当前环境已经稳定形成以下分层：

### 宿主机层
- 本地模型服务统一为 `oMLX / omxl`
- 入口：`http://127.0.0.1:8000/v1`

### Colima 层
- 当前资源基线：`12C / 24G / 100G`
- 负责 Docker daemon、网络、容器编排

### 容器层
- 主要包括：
  - `worker-chanpin`
  - `worker-sheji`
  - `worker-houduan`
  - `worker-qianduan`
  - `worker-ceshi`

---

## 3. V1 核心修复目标
本项目不是单纯补一页状态页，而是要 **直接修复当前运维与监控链路的 5 个关键问题**：

### 修复目标 1：收口分散命令行检查
当前 Colima、Docker、omxl、acceptance 状态分散在多个命令与终端窗口中。

V1 目标：
- 用统一 Web UI 收口状态查看入口
- 用结构化页面替代零散 CLI 输出
- 让核心状态在一个 Dashboard 中一眼可见

### 修复目标 2：替代手工执行检查命令
当前需要人工执行 `colima / docker / acceptance / curl` 才能判断系统是否健康。

V1 目标：
- 建立统一采集层
- 自动聚合 Colima / Docker / omxl / acceptance 数据
- 支持手动刷新与自动轮询
- 降低日常检查成本

### 修复目标 3：建立统一健康总览
当前没有真正的全局健康视角，缺少总览页、异常归并与关键指标汇总。

V1 目标：
- 建立 Dashboard 总览页
- 汇总 Colima、Docker、worker、omxl、acceptance 五大状态域
- 用状态卡、告警块、摘要指标统一呈现

### 修复目标 4：补齐低门槛可视操作
当前容器异常时只能回到终端手工处理，缺少前端直接操作能力。

V1 目标：
- 在网页端提供低风险操作入口
- 支持单容器：启动 / 停止 / 重启 / 查看日志
- 支持运行 health check / acceptance
- 保持高风险动作默认关闭或强确认

### 修复目标 5：升级为真正的运维控制台体验
当前状态页/脚本输出不够可视化，也不够像专业控制台。

V1 目标：
- 采用暗黑模式
- 使用卡片化布局、状态色、指标块、趋势图
- 提升信息层级、可读性与专业感
- 让页面既能看，也能控，还好看

---

## 4. 产品定位
产品定位不是普通监控页，而是：

# **Colima Control Center**

一个面向本地 AI + Docker + OpenClaw 编排环境的：
- 监控面板
- 控制台
- 诊断入口
- 验收与健康检查总览页

---

## 5. 目标用户
### 主要用户
- 本机开发者
- OpenClaw 编排维护者
- 本地 AI/容器环境维护者

### 典型使用场景
1. 快速查看 Colima 是否正常运行
2. 查看 worker 容器是否全部在线
3. 检查 omxl 服务是否健康
4. 查看 Docker 资源占用是否异常
5. 某个容器退出后，在网页端直接启动/重启
6. 需要一键重新跑 acceptance 验证主链

---

## 6. 设计原则
1. **默认只读优先，控制能力渐进开放**
2. **控制台风格，而不是命令结果堆表格**
3. **卡片化、状态化、分层化**
4. **先保证主链健康洞察，再加操作能力**
5. **危险动作必须有确认与风险提示**
6. **UI 默认暗黑风格，技术气质统一**
7. **所有页面都必须服务于“修复 5 个痛点”**

---

## 7. 功能范围

## 7.1 V1 必做（MVP）
### A. 总览 Dashboard
显示：
- Colima 状态
- 当前 profile
- Docker context
- CPU / 内存 / 磁盘配额
- 当前运行容器数
- worker 正常/异常数
- omxl 服务健康状态
- 最近一次 acceptance 结果
- 最近告警摘要

### B. Colima 状态页
显示：
- `colima list`
- `colima status`
- runtime / arch / vmType / mountType
- 当前资源配额
- VM 实际资源使用概览

### C. 容器监控页
显示：
- 容器列表
- 名称 / 镜像 / 状态 / 运行时长
- CPU / 内存 / 网络 / IO
- 端口映射
- 分类标签：worker / sandbox / test / other

支持操作：
- 启动单容器
- 停止单容器
- 重启单容器
- 查看日志 tail
- 手动刷新

### D. 存储页
显示：
- `docker system df`
- 镜像占用
- 容器占用
- 可回收空间
- Colima Docker 数据盘使用率

### E. 网络页
显示：
- Docker network 列表
- 端口映射
- worker 暴露端口
- 宿主机 omxl 访问链路说明

### F. 服务健康页
显示：
- omxl `/v1/models` 健康检查
- worker 状态检查
- acceptance 结果
- 最近失败原因（如有）

---

## 7.2 V2 增强功能
- 一键启动全部 worker
- 一键重启异常 worker
- 一键清理已退出容器
- 一键执行 acceptance
- 一键执行 `colima restart`
- 告警列表
- 日志详情面板
- 历史趋势图

---

## 7.3 V3 智能化增强
- 异常原因自动归因
- 给出修复建议
- 自动恢复策略
- 操作审计记录
- 历史健康趋势与风险评分

---

## 8. 数据来源
### Colima 数据
- `colima list`
- `colima status`
- `~/.colima/default/colima.yaml`（只读）

### Docker 数据
- `docker ps -a`
- `docker stats --no-stream`
- `docker system df`
- `docker inspect`
- `docker network ls`

### omxl 数据
- `GET /v1/models`
- 可选 `chat/completions` smoke test

### 项目主链数据
- `bash deployment/multi-agent-pinyin/scripts/zongkong_dispatch.sh accept`

---

## 9. 操作能力设计
### 9.1 推荐操作分级
#### 低风险操作（V1 可开放）
- 刷新状态
- 查看日志
- 启动单容器
- 停止单容器
- 重启单容器
- 运行健康检查
- 运行 acceptance

#### 中风险操作（V2 再开放）
- 启动全部 worker
- 重启全部异常 worker
- 清理已退出容器

#### 高风险操作（需强确认）
- 重启 Colima
- 删除容器
- 清理镜像
- 批量停止服务

### 9.2 操作链路
前端不能直接执行系统命令，统一采用：

**前端按钮 -> 后端控制层 -> 命令执行层 -> 返回结果**

这样可以：
- 保留权限边界
- 记录操作日志
- 对危险动作做确认
- 后续可接入审计与 RBAC

---

## 10. UI / UX 要求
### 视觉风格
- 暗黑模式
- 高对比状态色
- 运维控制台风格
- 卡片 + 指标块 + 趋势图
- 少用纯表格堆信息

### 首页布局建议
#### 第一屏
- Colima 状态卡
- Docker context 卡
- omxl 状态卡
- worker 总览卡
- CPU / 内存 / 磁盘卡
- 最近 acceptance 卡

#### 第二屏
- 容器状态矩阵
- 最近异常
- 最近操作/诊断结果

### 状态颜色建议
- 绿色：正常
- 黄色：警告
- 红色：异常
- 灰色：未启动/未知
- 蓝色：处理中

---

## 11. 技术实现建议
### 折中方案（FastAPI + 现代化轻量前端）
如果要兼顾开发速度、可维护性与暗黑科技感体验，V1 采用以下折中实现：

### 后端
- 使用 **FastAPI** 作为后端控制层与采集层
- 负责执行 shell 命令、缓存状态、聚合结果
- 对外提供极简 REST API，统一输出 JSON
- 所有控制动作统一走后端，前端不直接执行系统命令

### 前端
- 放弃繁重前端打包体系
- 直接采用 **单文件 HTML** 形态构建控制台页面
- 使用 **Vue 3（CDN 引入） + Tailwind CSS（CDN） + ECharts**
- 支持局部无感刷新、暗黑卡片布局与快速单兵开发
- 在保证体验的同时，把实现复杂度压到最低

### 技术取舍理由
- FastAPI 足够轻，适合快速封装系统探针与控制接口
- 单文件 HTML + CDN 技术栈可显著降低工程初始化与维护成本
- Vue 3 可承担局部状态刷新与交互控制
- Tailwind CSS 可快速落地暗黑控制台视觉风格
- ECharts 可提供资源趋势、异常统计与状态图表能力

### 数据结构建议
- `colima_status`
- `docker_summary`
- `docker_containers`
- `worker_status`
- `omxl_status`
- `acceptance_status`
- `alerts`

---

## 12. 告警规则（V1）
- Colima 未运行
- Docker context 非 `colima`
- 某 worker 缺失或退出
- omxl `/v1/models` 不可达
- Docker 数据盘使用率 > 80%
- acceptance 失败

---

## 13. 非目标
V1 不做：
- 多机器统一纳管
- Kubernetes 可视化
- 复杂权限系统
- 长期时序数据库
- 自动修复编排
- 通用云监控替代品

---

## 14. 验收标准
满足以下条件即可认为 V1 可交付：
1. 能看到 Colima 当前状态
2. 能看到 Docker context 与资源摘要
3. 能看到全部 worker 状态
4. 能看到 omxl 健康状态
5. 能手动启动/停止/重启单容器
6. 能触发 acceptance 并返回结果
7. 页面支持自动轮询
8. UI 暗黑风格、信息层级清晰、3 秒内完成刷新
9. 上述能力必须直接对应并收口 5 个核心修复目标

---

## 15. 版本结论
Colima Control Center V1 应先做成：

**可视化 + 轻控制 + 健康检查 + acceptance 总览**

先打通“看得清 + 控得住 + 主链可验收”，再逐步升级到智能诊断与自动恢复。
