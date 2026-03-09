# OpenClaw Fleet Console 页面原型

**更新时间**: 2026-03-09  
**目标**: 给多机 OpenClaw 控制台提供可直接进入实现阶段的页面原型。  
**范围**: 仅面向 OpenClaw Fleet 控制面。

---

## 1. 总体结构

Fleet Console 建议采用顶部导航 + 双层内容区：

### 顶部导航
- Chat
- Status
- Machines
- Sessions
- Audit
- Logs

### 全局顶部状态条
显示：
- 总机器数
- 在线机器数
- 降级机器数
- 离线机器数
- 当前告警数
- 最近刷新时间

---

## 2. Chat 页面原型

### 布局
三栏布局：

#### 左栏：机器/Agent 树
- Host
- Test
- Prod
- 每台机器下展开 agent

每项显示：
- 名称
- 在线状态点
- 最近活跃时间

#### 中栏：Session 列表
每个 session 显示：
- session_key（缩略）
- 最近消息摘要
- 最后活跃时间
- 状态标签：active / idle / waiting_tool / stuck / error

顶部操作：
- 新建会话
- 搜索 session
- 仅看异常 session

#### 右栏：聊天主区
包含：
- 当前 machine / agent / session 信息条
- 消息流
- tool use 展示块
- tool result 展示块
- 输入框
- 发送按钮

### 聊天页重点交互
- 切换机器不丢当前聊天上下文提示
- tool 阶段高亮展示
- stuck session 直接标红
- 一键跳转到该机器状态页

---

## 3. Status 页面原型

### 顶部汇总卡
- Machines Total
- Online
- Degraded
- Offline
- Security Alerts
- Stuck Sessions

### 主表格
每台机器一行，列建议：
- Machine
- Role
- Online
- Gateway
- Node
- Provider
- Sandbox
- Sessions
- Security
- Last Error
- Last Seen

### 右侧详情抽屉
点击机器后展开：
- 基本信息
- OpenClaw 版本
- Gateway URL / Dashboard URL
- Provider 配置摘要
- Sandbox 摘要
- Security audit 摘要
- 最近错误
- 最近 session 状态

### 状态页重点交互
- 支持按 role/status/error layer 筛选
- 支持按 error_time / warn_count 排序
- 支持从状态页跳到聊天页

---

## 4. Machines 页面原型

### 机器资产列表
每台机器显示：
- machine_name
- role
- owner
- gateway_url
- dashboard_url
- openclaw_version
- tags

### 操作
- 查看详情
- 打开聊天
- 打开状态
- 查看验收记录

---

## 5. Sessions 页面原型

### 会话总览表
字段：
- machine_name
- agent_name
- session_key
- channel
- last_message_time
- token_usage
- status

### 筛选
- 仅看 active
- 仅看 stuck
- 仅看 error
- 按机器筛选
- 按 agent 筛选

---

## 6. Audit 页面原型

### 汇总区
- critical 总数
- warn 总数
- info 总数
- 最近审计时间

### 机器维度表格
- machine_name
- critical
- warn
- info
- last_audit_time
- top_findings

---

## 7. Logs 页面原型

### 视图切换
- Gateway logs
- Node logs
- Session errors
- Tool errors
- Security events

### 过滤能力
- 按机器
- 按时间
- 按错误层
- 按级别

---

## 8. 移动端与桌面端原则

### 桌面端
优先完整三栏和多表格布局。

### 移动端
简化成：
- 上方机器选择
- 中部状态卡/聊天卡
- 下方消息区或详情区

---

## 9. MVP 页面范围

第一版建议只落：
- Chat
- Status
- Machines

这样最小可用。

---

## 10. 结论

这套原型已经足够进入 UI 开发。
第一阶段目标不是做复杂控制平台，而是先把多机聊天入口和多机状态入口做稳定。
