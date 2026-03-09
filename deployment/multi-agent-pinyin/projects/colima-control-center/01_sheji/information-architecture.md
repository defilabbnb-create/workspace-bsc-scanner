# Colima Control Center - 信息架构说明

## 设计目标
本信息架构直接服务于 5 个核心修复目标：
1. 收口分散命令行检查
2. 替代手工执行检查命令
3. 建立统一健康总览
4. 补齐低门槛可视操作
5. 升级为真正的运维控制台体验

同时在实现策略上默认匹配：
- 后端由 FastAPI 提供统一状态与控制 API
- 前端由单文件 HTML + Vue 3 + Tailwind CSS + ECharts 落地
- 页面结构优先服务“修复痛点”，避免引入重型前端工程负担

---

## 一级导航
### 1. Dashboard
用途：
- 作为全局总览首页
- 第一时间回答“系统现在是否健康”
- 直接收口命令分散、缺少总览两个问题

核心模块：
- Colima 状态卡
- Docker Context 状态卡
- omxl 状态卡
- Worker 总览卡
- CPU / 内存 / 磁盘资源卡
- Acceptance 状态卡
- 最近告警区
- 快捷操作区

---

### 2. Containers
用途：
- 统一管理所有容器状态
- 解决“异常容器只能靠命令行处理”的问题

核心模块：
- 容器搜索与筛选
- 容器卡片/表格切换
- 状态标签（running / exited / unhealthy / unknown）
- 容器资源用量
- 单容器操作按钮：start / stop / restart / logs

---

### 3. Storage
用途：
- 汇总 Docker 镜像、容器、volume 与可回收空间
- 解决“磁盘占用需要手工查”的问题

核心模块：
- Docker system df 摘要
- 镜像占用排行
- 容器占用排行
- Colima Docker 数据盘使用率
- 清理建议（只读提示）

---

### 4. Network
用途：
- 汇总 network、bridge、端口映射、omxl 访问链路
- 解决“端口和链路状态分散”的问题

核心模块：
- Docker networks 列表
- 容器端口映射
- host.docker.internal 路径说明
- omxl 链路说明

---

### 5. Health
用途：
- 聚合 omxl、worker、acceptance 健康检查
- 形成统一健康视角

核心模块：
- omxl 健康卡
- worker 健康矩阵
- acceptance 结果区
- 失败原因摘要
- 手动 health check / acceptance 按钮

---

### 6. Logs（可选）
用途：
- 统一查看容器与系统相关日志
- 降低 CLI tail 依赖

核心模块：
- 容器日志 tail
- 关键错误高亮
- 最近失败记录

---

## 页面关系
- Dashboard 是总入口
- Dashboard 可跳转到 Containers / Storage / Network / Health
- Health 与 Containers 互相关联
- Containers 与 Logs 互相关联

---

## 信息优先级
### P0（首屏必须看到）
- Colima 是否运行
- Docker context 是否正确
- omxl 是否可用
- worker 是否在线
- acceptance 是否通过

### P1（第二层）
- 容器资源占用
- 磁盘使用率
- 端口映射
- 最近异常

### P2（第三层）
- 日志细节
- 历史趋势
- 清理建议

---

## 交互原则
- 所有关键状态都必须可视化，不隐藏在折叠区域深处
- 所有低风险操作都应在相关对象附近直接可点
- 危险动作必须二次确认
- 不让用户为了一个结果来回切终端

---

## 结论
该信息架构的核心不是“多几个页面”，而是：
**把分散命令、分散状态、分散操作收口为一个真正可用的控制中心。**
