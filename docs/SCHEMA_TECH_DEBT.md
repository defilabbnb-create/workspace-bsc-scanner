# Schema Technical Debt

更新时间：2026-03-07

## 当前已收敛主链

- `scanner -> save_scan -> observed_contracts.metadata.latest_scan -> dashboard`
- dashboard 主展示链路已不再依赖 `scans.report_json`

## 剩余兼容层 / 技术债

### 1. `src/db.py::get_stats()` 里的 `risk_dist`
- 状态：**兼容保留**
- 现状：当前主字段为 `risk_distribution`
- 建议：确认无外部调用后，后续删除 `risk_dist`

### 2. `src/db.py::get_scan_by_address()`
- 状态：**兼容接口**
- 现状：仓内主展示路径已不再使用
- 建议：仅保留给归档/历史访问；若未来无调用方，可移除

### 3. `src/scan_optimizer.py` 对 `report_json` 的依赖
- 状态：**仍在使用**
- 用途：从完整报告中提取 `findings` / `vulnerability_types`
- 判断：合理，因为这是归档分析路径，不是 dashboard 主展示路径

### 4. `src/export.py` / `src/api.py`
- 状态：**直接基于 scans 导出/读取**
- 判断：当前可接受；它们属于导出/API 层，不要求改为 latest_scan 主口径
- 建议：若后续需要 lifecycle 联动 API，再单独设计响应 schema

## 收尾原则

1. 主展示统一走 `latest_scan`
2. 归档、导出、历史兼容允许继续使用 `scans/report_json`
3. 不为“清理而清理”破坏兼容路径
4. 下一轮若继续清债，优先删**无仓内引用**且**无兼容价值**的别名/接口
