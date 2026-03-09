# 告警规则文档

## 概述

告警系统提供结构化错误分类、严重性分级和聚合能力，确保系统状态可观测性和故障快速响应。

## 告警分类 (AlertCategory)

| 分类 | 描述 | 示例 |
|------|------|------|
| `DOCKER` | Docker 相关错误 | container, image, network, volume |
| `OMXL` | omxl API 错误 | http, api, 401, 500, timeout |
| `ACCEPTANCE` | Acceptance 测试错误 | zongkong, acceptance |
| `COLIMA` | Colima 虚拟机错误 | colima, vm, qemu |
| `STORAGE` | 存储相关错误 | storage, disk, space |
| `NETWORK` | 网络相关错误 | network, connection refused |

## 告警严重性 (AlertSeverity)

| 级别 | 说明 | 触发条件 |
|------|------|----------|
| `CRITICAL` | 严重错误，需立即处理 | 401 unauthorized, 认证失败 |
| `HIGH` | 高优先级错误 | failed, error, denied, 500 internal |
| `MEDIUM` | 中等优先级错误 | timeout, connection refused |
| `LOW` | 低优先级警告 | 其他警告信息 |

## 错误分类规则

### omxl 相关错误（最高优先级）
```python
if "401" in message:
    return AlertCategory.OMXL, AlertSeverity.CRITICAL
if "500" in message:
    return AlertCategory.OMXL, AlertSeverity.HIGH
if "timeout" in message:
    return AlertCategory.OMXL, AlertSeverity.MEDIUM
```

### Acceptance 相关错误
```python
if "acceptance" in message or "zongkong" in message:
    if "failed" in message or "error" in message:
        return AlertCategory.ACCEPTANCE, AlertSeverity.HIGH
```

### Colima 相关错误
```python
if "colima" in message or "vm" in message:
    if "failed" in message or "error" in message:
        return AlertCategory.COLIMA, AlertSeverity.HIGH
```

### Docker 相关错误
```python
if "docker" in message or "container" in message:
    if "permission denied" in message:
        return AlertCategory.DOCKER, AlertSeverity.HIGH
    if "failed" in message:
        return AlertCategory.DOCKER, AlertSeverity.MEDIUM
```

## 告警聚合策略

### 聚合维度
1. **按组件**：colima, docker_context, containers, omxl, acceptance
2. **按严重性**：critical, high, medium, low
3. **时间窗口**：30 秒缓存

### 整体健康度计算
```
无告警 → LOW
有 medium → MEDIUM
有 high → HIGH
有 critical → CRITICAL
```

### 聚合输出结构
```json
{
  "alerts": [...],
  "summary": {
    "total": 10,
    "by_severity": {
      "critical": 1,
      "high": 2,
      "medium": 3,
      "low": 4
    },
    "by_component": {
      "colima": 2,
      "omxl": 3,
      "acceptance": 1
    },
    "overall_severity": "high"
  },
  "timestamp": 1234567890
}
```

## API 端点

### GET /api/alerts
获取所有告警聚合信息

### POST /api/alerts/clear?component=xxx
清除告警（可选按组件）

## 降级策略

为避免子探针失败导致整体不可用，采用以下降级策略：

1. **安全包装器**：`_safe_probe()` 确保探针失败返回降级结果
2. **安全缓存**：`_safe_cached()` 即使 builder 失败也返回错误状态
3. **不影响调用链**：子组件失败不中断整体健康检查

## 实现示例

```python
# 探针调用（安全包装）
result = _safe_probe(_probe_omxl, "warning")

# 告警注册
alert = Alert(
    id="omxl_abc123",
    severity=AlertSeverity.HIGH,
    category=AlertCategory.OMXL,
    status=AlertStatus.ACTIVE,
    message="omxl http 500",
    component="omxl",
    timestamp=int(time.time()),
)
register_alert(alert)

# 告警聚合
alerts = _get_cached_alerts()
```

## 监控建议

1. **实时监控**：轮询 `/api/alerts` 端点
2. **告警通知**：根据 overall_severity 触发不同级别通知
3. **历史分析**：记录告警趋势，识别高频故障