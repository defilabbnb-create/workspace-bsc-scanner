# OpenClaw Fleet 控制台产品结构文档

**更新时间**: 2026-03-09  
**目标**: 为多测试机 + 主机 + 正式机提供统一控制面。  
**范围**: 仅面向 OpenClaw 多机管理，不包含业务项目功能。

---

## 1. 产品目标

当存在多台 OpenClaw 机器时，需要一个统一控制台，解决两个核心问题：

1. **聊天统一入口**
   - 从一个页面进入不同机器上的 agent

2. **状态统一入口**
   - 从一个页面看到所有机器健康状态

控制台本质上是 **OpenClaw Fleet Console**。

---

## 2. 目标机器范围

控制台需要覆盖：
- 主机
- 测试机 A1 / A2 / A3
- 正式机 P1 / P2 / P3
- 后续新增机器

每台机器都抽象成一个 `Machine` 实体。

---

## 3. 控制台信息架构

推荐最小结构：

1. **Chat**
2. **Status**
3. **Machines**
4. **Sessions**
5. **Audit**
6. **Logs**

---

## 4. 页面说明

### 4.1 Chat
统一进入各机器聊天。

### 4.2 Status
统一看所有机器健康状态。

### 4.3 Machines
机器资产清单，记录角色、地址、版本、责任人。

### 4.4 Sessions
按机器查看会话、最近活跃 session、卡住的 session。

### 4.5 Audit
查看各机器安全审计状态。

### 4.6 Logs
按机器聚合最近错误、最近告警、关键运行日志。

---

## 5. 核心对象模型

### Machine
字段建议：
- machine_id
- machine_name
- role（host / test / prod）
- gateway_url
- dashboard_url
- openclaw_version
- node_version
- online_status
- owner
- tags

### Agent
字段建议：
- agent_name
- machine_id
- model
- sandbox_enabled
- last_heartbeat
- tool_status

### Session
字段建议：
- session_key
- machine_id
- agent_name
- channel
- last_message_time
- token_usage
- status

### AuditSummary
字段建议：
- machine_id
- critical_count
- warn_count
- info_count
- last_audit_time

---

## 6. 核心流程

### 6.1 机器发现
控制台录入或同步每台机器的：
- 标识
- gateway 地址
- dashboard 地址
- 角色
- 当前版本

### 6.2 状态采集
周期性采集：
- gateway 状态
- node 状态
- provider 状态
- sandbox 状态
- security audit 摘要
- 最近 session 活跃度

### 6.3 聊天转发
用户在控制台选择目标机器后：
- 选择 machine
- 选择 agent
- 进入该 machine 的聊天会话

---

## 7. 最小可交付版本（MVP）

第一阶段只做：

1. **Chat 页面**
2. **Status 页面**
3. **Machines 页面**

这样先解决：
- 怎么找机器
- 怎么跟机器聊
- 怎么看机器活着没

---

## 8. 二阶段增强

第二阶段补：
- Sessions 页面
- Audit 页面
- Logs 页面
- 告警聚合
- 机器分组筛选
- 故障高亮

---

## 9. 权限建议

建议至少分 3 类角色：
- Admin：全量可见、可操作
- Operator：可查看状态，可聊天，可重试
- Viewer：只读

---

## 10. 关键设计原则

- 不把业务项目混进 Fleet 控制台
- 控制台只做 OpenClaw 控制面
- 先把多机统一视图做出来，再谈复杂编排
- 所有状态优先可观测，其次才是可操作

---

## 11. 当前结论

如果后面要跑多测试机和多正式机，必须补这个 Fleet 控制台。

没有它，多机一多就会出现：
- 不知道该和哪台机器聊天
- 不知道哪台机器挂了
- 不知道哪台机器 provider/sandbox 异常
- 不知道哪台机器 session 卡死
