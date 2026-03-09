# Colima Control Center - Status Schema

## 目标
为 FastAPI 后端与单文件 HTML 前端提供统一、稳定、可降级的 JSON 数据契约。

## 通用响应结构
所有状态接口统一返回：

```json
{
  "status": "healthy",
  "message": "overview aggregated",
  "updated_at": 1770000000,
  "data": {}
}
```

## 字段约束
- `status`: `healthy | warning | error | unknown | success`
- `message`: 面向页面展示的简短说明
- `updated_at`: Unix 时间戳（秒）
- `data`: 结构化业务负载

---

## GET /api/status/overview
```json
{
  "status": "healthy",
  "message": "overview aggregated",
  "updated_at": 1770000000,
  "data": {
    "colima": {},
    "docker_context": {},
    "containers": {},
    "omxl": {},
    "acceptance": {}
  }
}
```

## GET /api/status/containers
```json
{
  "status": "healthy",
  "message": "4 containers",
  "updated_at": 1770000000,
  "command": "docker ps -a --format {{json .}}",
  "data": {
    "items": [
      {
        "Names": "worker-chanpin",
        "Image": "openclaw/worker:latest",
        "Status": "Up 10 minutes"
      }
    ],
    "total": 4,
    "running": 3,
    "exited": 1
  }
}
```

## GET /api/status/storage
```json
{
  "status": "healthy",
  "message": "storage summary ready",
  "updated_at": 1770000000,
  "data": {
    "raw": "docker system df output or parsed json"
  }
}
```

## GET /api/status/network
```json
{
  "status": "healthy",
  "message": "3 networks",
  "updated_at": 1770000000,
  "data": {
    "items": []
  }
}
```

## GET /api/status/health
```json
{
  "status": "healthy",
  "message": "health aggregated",
  "updated_at": 1770000000,
  "data": {
    "colima": {},
    "docker_context": {},
    "omxl": {},
    "acceptance": {}
  }
}
```

---

## 控制接口响应
### POST /api/control/container/start
### POST /api/control/container/stop
### POST /api/control/container/restart
### POST /api/control/acceptance/run

统一返回：
```json
{
  "status": "success",
  "message": "container restarted",
  "updated_at": 1770000000,
  "data": {
    "target": "worker-chanpin",
    "action": "restart",
    "stdout": "",
    "stderr": ""
  }
}
```

## 错误降级规则
- 任一子系统失败，不中断整个接口
- 失败对象返回 `status=error`
- `message` 必须可读
- 保留 `stderr` 或 `raw` 便于前端展示诊断信息

## 与 5 个痛点的映射
1. overview / health -> 收口分散状态
2. status APIs -> 替代手工检查
3. overview / dashboard -> 建立统一总览
4. control APIs -> 补齐低门槛操作
5. 稳定 schema -> 支撑控制台级前端体验
