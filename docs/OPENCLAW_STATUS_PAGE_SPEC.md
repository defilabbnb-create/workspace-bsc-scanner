# OpenClaw 状态页字段定义

**更新时间**: 2026-03-09  
**目标**: 定义多机 Fleet 控制台的状态页字段，统一主机/测试机/正式机展示标准。  
**范围**: 仅面向 OpenClaw 状态信息。

---

## 1. 页面目标

状态页的目标只有一个：

**一眼看出所有机器是否健康。**

因此状态页字段必须满足：
- 足够少，避免噪音
- 足够关键，能快速判断故障层
- 支持颜色分级

---

## 2. 机器级核心字段

每台机器必须显示：

### 基础标识
- `machine_name`
- `machine_role`（host / test / prod）
- `machine_id`
- `owner`
- `tags`

### 在线状态
- `online_status`（online / degraded / offline）
- `last_heartbeat`
- `last_seen`

### OpenClaw 运行状态
- `gateway_status`
- `node_status`
- `dashboard_url`
- `openclaw_version`
- `node_version`

### Provider 状态
- `provider_status`
- `provider_base_url`
- `current_model`
- `context_window`

### Sandbox 状态
- `sandbox_enabled`
- `sandbox_status`
- `workspace_access`
- `docker_status`

### 会话状态
- `active_sessions`
- `last_session_time`
- `stuck_sessions`

### 安全状态
- `security_critical`
- `security_warn`
- `security_info`
- `last_audit_time`

### 故障状态
- `last_error`
- `error_layer`
- `error_time`

---

## 3. 字段解释

### `online_status`
取值：
- `online`：正常
- `degraded`：部分异常但仍可用
- `offline`：不可用

### `gateway_status`
取值建议：
- `running`
- `unreachable`
- `restarting`
- `unknown`

### `node_status`
取值建议：
- `running`
- `stopped`
- `error`
- `unknown`

### `provider_status`
取值建议：
- `ok`
- `timeout`
- `misconfigured`
- `down`

### `sandbox_status`
取值建议：
- `ok`
- `disabled`
- `docker_missing`
- `workspace_readonly`
- `error`

### `docker_status`
取值建议：
- `ok`
- `missing`
- `daemon_down`
- `unknown`

### `error_layer`
取值建议：
- `gateway`
- `node`
- `provider`
- `sandbox`
- `tool`
- `channel`
- `security`

---

## 4. 颜色规范

### 绿色
表示健康：
- gateway 正常
- node 正常
- provider 正常
- sandbox 正常
- 无 critical

### 黄色
表示告警：
- 有 warn
- 某组件降级
- provider 偶发超时
- session 堆积

### 红色
表示故障：
- gateway 不可达
- node 未运行
- provider down
- sandbox 错误
- security critical > 0

---

## 5. 页面布局建议

### 顶部总览卡
展示：
- 总机器数
- 在线机器数
- 降级机器数
- 离线机器数
- 安全告警机器数

### 中部机器表格
每台机器一行，至少显示：
- machine_name
- role
- online_status
- gateway_status
- node_status
- provider_status
- sandbox_status
- active_sessions
- security_warn / critical
- last_error

### 右侧详情抽屉
点击机器后展开：
- 版本信息
- dashboard 地址
- provider 详情
- sandbox 详情
- 最近报错
- 最近 audit 摘要

---

## 6. 筛选与排序

状态页至少支持：
- 按角色筛选（host/test/prod）
- 按状态筛选（online/degraded/offline）
- 按错误层筛选
- 按最近错误时间排序
- 按安全风险排序

---

## 7. 刷新策略

建议：
- 状态自动刷新：15~30 秒
- 错误变化即时高亮
- 手动刷新按钮保留

---

## 8. MVP 必备字段

如果第一版字段要压缩，最少保留：
- machine_name
- role
- online_status
- gateway_status
- node_status
- provider_status
- sandbox_status
- active_sessions
- security_critical
- security_warn
- last_error
- last_seen

---

## 9. 结论

状态页不是日志页，也不是调试页。

状态页只负责一件事：
**快速判断哪台机器坏了，坏在哪一层。**
