# OpenClaw 机器状态数据结构 Schema

**更新时间**: 2026-03-09  
**目标**: 定义 Fleet Console 状态页与机器总览所需的统一数据结构。  
**范围**: 仅面向 OpenClaw 多机状态。

---

## 1. 顶层结构

```json
{
  "fleet": {
    "generated_at": "2026-03-09T16:36:00+08:00",
    "total_machines": 3,
    "online": 2,
    "degraded": 1,
    "offline": 0,
    "machines": []
  }
}
```

---

## 2. Machine Schema

```json
{
  "machine_id": "mac-studio-a1",
  "machine_name": "A1 Test Machine",
  "role": "test",
  "owner": "v188",
  "tags": ["a1", "mlx", "sandbox"],
  "online_status": "online",
  "last_heartbeat": "2026-03-09T16:35:12+08:00",
  "last_seen": "2026-03-09T16:35:12+08:00",
  "gateway": {
    "status": "running",
    "reachable": true,
    "url": "ws://127.0.0.1:18789",
    "dashboard_url": "http://127.0.0.1:18789/"
  },
  "node": {
    "status": "running"
  },
  "runtime": {
    "openclaw_version": "2026.3.2",
    "node_version": "25.6.0",
    "os": "macos 26.3.1",
    "channel": "stable"
  },
  "provider": {
    "status": "ok",
    "base_url": "http://127.0.0.1:1234/v1",
    "model": "qwen3.5-122b-a10b-mlx-finetuned",
    "context_window": 16384,
    "max_tokens": 1024
  },
  "sandbox": {
    "enabled": true,
    "status": "ok",
    "workspace_access": "rw",
    "docker_status": "ok"
  },
  "sessions": {
    "active_count": 12,
    "stuck_count": 1,
    "last_session_time": "2026-03-09T16:34:30+08:00"
  },
  "security": {
    "critical": 0,
    "warn": 2,
    "info": 1,
    "last_audit_time": "2026-03-09T16:20:00+08:00"
  },
  "error": {
    "last_error": "Credentials dir is readable by others",
    "layer": "security",
    "time": "2026-03-09T16:20:00+08:00"
  }
}
```

---

## 3. 字段枚举建议

### role
- `host`
- `test`
- `prod`

### online_status
- `online`
- `degraded`
- `offline`

### gateway.status
- `running`
- `unreachable`
- `restarting`
- `unknown`

### node.status
- `running`
- `stopped`
- `error`
- `unknown`

### provider.status
- `ok`
- `timeout`
- `misconfigured`
- `down`

### sandbox.status
- `ok`
- `disabled`
- `docker_missing`
- `workspace_readonly`
- `error`

### sandbox.docker_status
- `ok`
- `missing`
- `daemon_down`
- `unknown`

### error.layer
- `gateway`
- `node`
- `provider`
- `sandbox`
- `tool`
- `channel`
- `security`

---

## 4. 最小前端可用字段

如果前端先做 MVP，至少需要：

```json
{
  "machine_id": "mac-studio-a1",
  "machine_name": "A1 Test Machine",
  "role": "test",
  "online_status": "online",
  "gateway": { "status": "running" },
  "node": { "status": "running" },
  "provider": { "status": "ok", "model": "qwen3.5-122b-a10b-mlx-finetuned" },
  "sandbox": { "status": "ok" },
  "sessions": { "active_count": 12, "stuck_count": 1 },
  "security": { "critical": 0, "warn": 2 },
  "error": { "last_error": "", "layer": "" },
  "last_seen": "2026-03-09T16:35:12+08:00"
}
```

---

## 5. 结论

这份 schema 已经足够支撑：
- Status 页面
- Machines 页面
- 告警聚合
- 会话异常高亮
