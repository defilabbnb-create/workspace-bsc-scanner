# Colima Control Center - 组件清单（前端）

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
