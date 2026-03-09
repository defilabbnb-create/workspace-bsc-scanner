# Colima Control Center - 组件清单（前端）

## Task-007 新增组件

### AlertSummary (增强)
- **位置**: Dashboard 顶部
- **功能**: 展示系统 alerts
- **级别**: info/warning/error/success
- **特性**: error 级别高亮 (pulse 动画)

### EmptyState (增强)
- **位置**: Dashboard Alerts, Containers
- **功能**: 空态展示
- **样式**: 图标 + 标题 + 说明文字

### ErrorState (增强)
- **位置**: Storage, Network, Health, Containers
- **功能**: 错误态展示
- **样式**: 红色边框 + 错误信息

### LoadingOverlay (增强)
- **位置**: 全局
- **功能**: 加载遮罩
- **样式**: spinner + Loading text

### Toast (增强)
- **位置**: 右上角
- **功能**: 操作反馈提示
- **类型**: success/error/info
- **自动消失**: 3s

### DebugIndicator (新增)
- **位置**: 右下角
- **功能**: 调试模式标识
- **开启方式**: URL ?debug=1

---

## 核心页面组件

### Dashboard
- `StatusCard`
- `MetricCard`
- `AlertSummary`
- `QuickActions`
- `RefreshBar`
- `TrendChart`

### Containers
- `ContainerFilterBar`
- `ContainerCard`
- `ContainerTable`
- `ActionButtonGroup`
- `LogsDrawer`

### Storage
- `StorageSummaryCard`
- `UsageBar`
- `TopUsageChart`

### Network
- `NetworkListCard`
- `PortMappingTable`
- `OmxlPathCard`

### Health
- `HealthMatrix`
- `AcceptanceResultCard`
- `FailureReasonPanel`

## 全局交互组件
- `Toast`
- `ConfirmDialog`
- `AutoRefreshToggle`
- `LoadingOverlay`
- `EmptyState`
- `ErrorState`

## 状态映射
- success / running -> 绿色
- warning -> 黄色
- error / unhealthy -> 红色
- idle / unknown -> 灰色
- processing -> 蓝色

## 前端实现原则
- 优先组件复用，避免同类卡片重复拼写
- 所有组件都要明确服务于 5 个核心痛点之一
- 数据读取统一走后端 REST API
- 操作反馈必须即时可见
