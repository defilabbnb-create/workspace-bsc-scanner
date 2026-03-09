# Colima Control Center - Status Schema

## 目标
为 FastAPI 后端与单文件 HTML 前端提供统一、稳定、可降级的 JSON 数据契约。

## 通用响应结构
```json
{
  "status": "healthy",
  "message": "overview aggregated",
  "updated_at": 1770000000,
  "data": {}
}
```

## 字段约束
- `status`: `healthy | warning | error | unknown | success | running`
- `message`: 面向页面展示的简短说明
- `updated_at`: Unix 时间戳（秒）
- `data`: 结构化业务负载
- `command`: 可选，便于诊断的底层命令或请求信息

---

## GET /api/status/overview
聚合：`colima / docker_context / containers / omxl / acceptance`

## GET /api/status/containers
```json
{
  "status": "healthy",
  "message": "4 containers",
  "updated_at": 1770000000,
  "command": "docker ps -a --format {{json .}}",
  "data": {
    "items": [],
    "total": 4,
    "running": 3,
    "exited": 1
  }
}
```

## GET /api/status/storage
返回 Docker 磁盘占用摘要。

## GET /api/status/network
返回 Docker network 列表摘要。

## GET /api/status/health
聚合：`colima / docker_context / omxl / acceptance`

## GET /api/status/logs?name=<container>&tail=120
```json
{
  "status": "healthy",
  "message": "logs ready",
  "updated_at": 1770000000,
  "command": "docker logs --tail=120 worker-chanpin",
  "data": {
    "name": "worker-chanpin",
    "stdout": "...",
    "stderr": ""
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
  "message": "command completed",
  "updated_at": 1770000000,
  "data": {
    "command": "docker restart worker-chanpin",
    "stdout": "worker-chanpin",
    "stderr": "",
    "returncode": 0
  }
}
```

## 错误降级规则
- 任一子系统失败，不中断整个接口
- 失败对象返回 `status=error`
- `message` 必须可读
- 保留 `stderr` / `raw` / `command` 供前端展示诊断信息

## 与 5 个痛点的映射
1. overview / health -> 收口分散状态
2. status APIs -> 替代手工检查
3. overview / dashboard -> 建立统一总览
4. control APIs / logs -> 补齐低门槛操作
5. 稳定 schema -> 支撑控制台级前端体验
