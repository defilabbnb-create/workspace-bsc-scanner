# Scan Schema Boundary

更新时间：2026-03-07

## 展示与存储职责边界

- `observed_contracts.metadata.latest_scan`
  - 用途：仪表盘、生命周期、单地址查看、历史联动的**主展示口径**
  - 字段：`risk_score`、`risk_level`、`total_findings`、`scan_time`、`summary`、`contract_name`、`capability_coverage`、`degraded_flags`、`priority_level`、`priority_reason`

- `scans.report_json`
  - 用途：**完整报告归档**、兼容旧导出/历史明细、保留原始扫描上下文
  - 不再作为 dashboard 主展示依赖

## 当前约定

1. `scanner.scan(..., save=True)` 先写入 `scans`
2. 再同步回写 `observed_contracts.metadata.latest_scan`
3. dashboard / lifecycle 视图优先读取 `latest_scan`
4. `report_json` 保留，但仅用于归档与兼容路径

## 目标

- 避免 dashboard / db / scanner 三处字段口径漂移
- 保持主链路：`scanner -> save_scan -> observed_contracts.latest_scan -> dashboard`
- 让生命周期视图直接反映最新同步结果，而不是依赖旧 report fallback
