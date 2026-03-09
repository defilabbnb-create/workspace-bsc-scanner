# Task-006 完成报告

## 目标
把 FastAPI 后端从可联调骨架推进到稳定可用版

## 完成项

### 1. 补 alerts 聚合能力 ✅

**文件**: `system_probe.py`

- 实现 `_aggregate_alerts()` - 聚合所有组件告警
  - 按严重性统计 (critical/high/medium/low)
  - 按组件分组统计
  - 计算整体健康度

- 实现 `_get_cached_alerts()` - 缓存聚合结果 (30 秒 TTL)

- 实现 `_clear_alert_cache()` - 清除缓存

- 新增 API 端点:
  - `GET /api/alerts` - 获取所有告警聚合信息
  - `POST /api/alerts/clear?component=xxx` - 清除告警

### 2. 做结构化错误分类/降级 ✅

**文件**: `system_probe.py`

- 实现 `_classify_error_message()` - 结构化错误分类
  - 支持 6 种分类：DOCKER, OMXL, ACCEPTANCE, COLIMA, STORAGE, NETWORK
  - 支持 4 级严重性：CRITICAL, HIGH, MEDIUM, LOW
  - 优先级规则：omxl > acceptance > colima > docker > storage > network

- 错误分类规则:
  - CRITICAL: 401 unauthorized
  - HIGH: failed, error, denied, 500 internal
  - MEDIUM: timeout, connection refused
  - LOW: 其他警告

### 3. 改善 health/overview 的稳定性 ✅

**文件**: `system_probe.py`

- 实现 `_safe_probe()` - 安全探针包装器
  - 即使探针失败也返回降级结果
  - 避免子探针失败导致整体不可用

- 实现 `_safe_cached()` - 安全缓存函数
  - builder 失败时返回错误状态但不中断调用链

- 更新 `get_overview_status()` 和 `get_health_status()`
  - 使用安全包装器包装所有子探针
  - 确保整体健康检查不受单个子组件影响

### 4. 补 alerts_rules.md ✅

**文件**: `alerts_rules.md`

- 告警分类说明
- 严重性分级标准
- 错误分类规则
- 告警聚合策略
- API 端点文档
- 降级策略说明

### 5. 补 task-006-report.md ✅

当前文档

### 6. 运行最小验证 ✅

```bash
python3 -m py_compile system_probe.py control_api.py
# 编译通过，无语法错误
```

### 7. Git 提交

## 代码变更摘要

### system_probe.py
- 新增 `_generate_alert_id()` - 使用 hashlib 替代内置 hash
- 完善 `_classify_error_message()` - 结构化错误分类
- 新增 `_safe_probe()` 和 `_safe_cached()` - 安全包装器
- 更新 `get_overview_status()` 和 `get_health_status()` - 使用安全包装器
- 新增告警聚合相关函数

### control_api.py
- 新增导入 `_aggregate_alerts`, `_get_cached_alerts`
- 新增 `GET /api/alerts` 端点
- 新增 `POST /api/alerts/clear` 端点

### alerts_rules.md
- 新增告警规则文档

## 验证结果

✅ Python 编译通过
✅ 无语法错误
✅ API 端点完整

## 提交 Hash

待 git commit 后填写