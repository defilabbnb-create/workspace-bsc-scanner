# OpenClaw Chat / Status API 契约

**更新时间**: 2026-03-09  
**目标**: 为 Fleet Console 的聊天页和状态页定义最小 API 契约。  
**范围**: 仅面向 OpenClaw 多机控制面。

---

## 1. 设计原则

API 第一版只解决 3 件事：
1. 拉机器状态
2. 拉聊天会话
3. 给目标机器发消息

---

## 2. Status API

### 2.1 获取全量机器状态

**GET** `/api/fleet/machines`

响应示例：

```json
{
  "generated_at": "2026-03-09T16:36:00+08:00",
  "total": 3,
  "online": 2,
  "degraded": 1,
  "offline": 0,
  "machines": []
}
```

### 2.2 获取单台机器状态

**GET** `/api/fleet/machines/{machine_id}`

响应：
- 返回单台 machine schema

---

## 3. Chat API

### 3.1 获取机器下 agent 列表

**GET** `/api/fleet/machines/{machine_id}/agents`

响应示例：

```json
{
  "machine_id": "mac-studio-a1",
  "agents": [
    {
      "agent_name": "main",
      "model": "qwen3.5-122b-a10b-mlx-finetuned",
      "sandbox_enabled": true,
      "last_heartbeat": "2026-03-09T16:35:12+08:00"
    }
  ]
}
```

### 3.2 获取 agent 最近 session 列表

**GET** `/api/fleet/machines/{machine_id}/agents/{agent_name}/sessions`

响应示例：

```json
{
  "machine_id": "mac-studio-a1",
  "agent_name": "main",
  "sessions": [
    {
      "session_key": "agent:main:telegram:direct:6291...",
      "channel": "telegram",
      "last_message_time": "2026-03-09T16:34:30+08:00",
      "message_preview": "下一步是什么",
      "status": "active"
    }
  ]
}
```

### 3.3 获取单个 session 消息

**GET** `/api/fleet/sessions/{session_key}/messages`

响应示例：

```json
{
  "session_key": "agent:main:telegram:direct:6291...",
  "messages": [
    {
      "role": "user",
      "content": "下一步是什么",
      "time": "2026-03-09T16:22:00+08:00"
    },
    {
      "role": "assistant",
      "content": "下一步直接做 3 件事...",
      "time": "2026-03-09T16:22:05+08:00"
    }
  ]
}
```

### 3.4 新建会话

**POST** `/api/fleet/machines/{machine_id}/agents/{agent_name}/sessions`

请求示例：

```json
{
  "message": "Hello",
  "channel": "direct"
}
```

响应示例：

```json
{
  "session_key": "agent:main:main",
  "status": "created"
}
```

### 3.5 向现有 session 发消息

**POST** `/api/fleet/sessions/{session_key}/messages`

请求示例：

```json
{
  "message": "继续执行"
}
```

响应示例：

```json
{
  "status": "accepted",
  "session_key": "agent:main:main"
}
```

---

## 4. 异常状态返回

建议统一：

```json
{
  "error": true,
  "code": "MACHINE_OFFLINE",
  "message": "Target machine is offline"
}
```

常见错误码：
- `MACHINE_OFFLINE`
- `AGENT_NOT_FOUND`
- `SESSION_NOT_FOUND`
- `PROVIDER_UNAVAILABLE`
- `CHANNEL_CONFLICT`
- `SANDBOX_ERROR`

---

## 5. 前端联动建议

- Status 页读取 `/api/fleet/machines`
- Chat 左栏读取 `/api/fleet/machines/{machine_id}/agents`
- Session 列表读取 `/api/fleet/machines/{machine_id}/agents/{agent_name}/sessions`
- 聊天消息读取 `/api/fleet/sessions/{session_key}/messages`
- 发消息走 `POST /api/fleet/sessions/{session_key}/messages`

---

## 6. MVP 结论

第一版 API 不需要复杂。
只要能：
- 拉状态
- 拉会话
- 发消息

就足够支撑多测试机 + 主机 + 正式机的统一控制台。
