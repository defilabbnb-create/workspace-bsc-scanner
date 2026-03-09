# OpenClaw 纯净多机部署 Runbook

**更新时间**: 2026-03-09  
**目标**: 把测试机上的 OpenClaw 部署步骤固化成一份可直接复制到正式机器的标准手册。  
**范围**: 仅包含 OpenClaw 自身部署、Gateway/Node/Agent、Sandbox、模型接入、健康检查、多机复制。  
**不包含**: 任何业务项目代码、扫描脚本、项目专用服务、项目目录结构。

---

## 1. 部署目标

目标是把每台机器都部署成一套**干净、可复制、可验收**的 OpenClaw 节点。

每台机器至少具备以下能力：
- 运行 `openclaw gateway`
- 运行 `openclaw node`
- 承载至少一个 agent
- 支持本地或远程模型接入
- 支持 sandbox（如启用）
- 可被统一验证、统一巡检、统一扩容

---

## 2. 标准架构

推荐统一采用以下结构：

### 单机标准形态
- 1 个 OpenClaw Gateway
- 1 个 OpenClaw Node
- 1 套 `~/.openclaw` 配置目录
- 1 份稳定的模型 Provider 配置
- 1 个默认 agent（例如 `main`）

### 多机标准形态
每台机器都独立具备：
- 自己的 Gateway
- 自己的 Node
- 自己的本地配置
- 自己的健康检查与日志

不要在同一台机器上长期并行跑多个 gateway，除非明确隔离：
- 不同端口
- 不同配置目录
- 不同 token / state

---

## 3. 正式机器前置要求

### 操作系统
推荐：
- macOS（Apple Silicon）

也可扩展到其他系统，但本 Runbook 以当前稳定基线为准。

### 必备软件
每台机器至少具备：
- `node`
- `npm` 或 `pnpm`
- `openclaw`
- `git`
- `curl`
- `python3`（如需要 Python 工具链）

### 若启用 sandbox
还需要：
- Docker CLI
- Docker daemon 可用
- `docker version` 正常

---

## 4. 安装 OpenClaw

### 4.1 安装 OpenClaw
根据环境采用标准安装方式，例如：

```bash
npm install -g openclaw
```

安装完成后验证：

```bash
openclaw --help
openclaw status
```

### 4.2 确认版本

```bash
openclaw status
```

如果看到可用更新，可统一在灰度机验证后升级：

```bash
openclaw update
```

**原则**：
- 测试机先升级
- 验证通过后再升级正式机
- 不要所有机器同时升级

---

## 5. 标准目录

OpenClaw 默认核心目录：

- 配置目录：`~/.openclaw`
- Gateway 配置：`~/.openclaw/openclaw.json`
- 凭证目录：`~/.openclaw/credentials`

建议检查权限：

```bash
chmod 700 ~/.openclaw/credentials
```

---

## 6. Gateway / Node 基础部署

### 6.1 检查 Gateway 状态

```bash
openclaw gateway status
openclaw status
```

### 6.2 启动 Gateway

```bash
openclaw gateway start
```

### 6.3 重启 Gateway

```bash
openclaw gateway restart
```

### 6.4 停止 Gateway

```bash
openclaw gateway stop
```

### 6.5 验证 Gateway

```bash
openclaw status
```

预期检查项：
- Gateway reachable
- Dashboard 可访问
- Gateway service loaded/running
- Node service loaded/running

---

## 7. 单机必须遵守的约束

### 7.1 一台机器只保留一个主 Gateway
避免以下问题：
- channel 冲突
- token 冲突
- session 写入异常
- transcript 修复失败
- 控制面混乱

### 7.2 一个 bot token 不要被多个 gateway 同时消费
否则容易出现：
- Telegram `409 conflict`
- gateway 被反复中断
- 聊天记录异常
- UI 看起来像会话丢失

### 7.3 Control UI 默认保持本地
如果只本机使用，保持 loopback 即可。

如果走反向代理，必须补 `trustedProxies`，否则会留下安全告警。

---

## 8. Sandbox 标准基线

如果正式机器需要启用 sandbox，统一按以下基线。

### 8.1 前置条件
必须满足：

```bash
docker version
```

若失败，先解决 Docker 问题，不要继续排查 OpenClaw。

### 8.2 推荐配置原则
- `sandbox.mode = "all"`
- `sandbox.workspaceAccess = "rw"`

### 8.3 验证点
需要确认：
- agent 能启动 sandbox
- sandbox 内能正常执行工具
- workspace 不是只读
- tool write / read 能闭环

如果看到类似错误：
- `Sandbox mode requires Docker, but the "docker" command was not found in PATH.`
- `Sandbox path is read-only; cannot create directories: /workspace`

说明 sandbox 基础设施未完成，不要进入业务测试阶段。

---

## 9. 模型接入标准

OpenClaw 可以接本地模型或远程模型，但正式多机部署必须统一口径。

### 9.1 统一配置原则
每台机器部署前，先确认：
- provider 类型
- `baseUrl`
- model id
- contextWindow
- maxTokens
- 是否需要 OpenAI 兼容参数

### 9.2 验证项
至少验证：
- `openclaw status` 正常
- agent 可发起一次最小消息请求
- 长 prompt 不报 context 不兼容错误
- tool calling 不因 provider 兼容问题中断

### 9.3 上线前必须确认的风险
- 声称的 `contextWindow` 不能高于真实服务能力
- 否则会出现 prompt 保留长度大于上下文长度之类错误
- 一旦出现，优先收敛 provider 参数，而不是误判为 gateway/sandbox 故障

---

## 10. 正式机器标准部署步骤

以下步骤每台机器严格一致执行。

### Step 1：安装基础依赖

```bash
node -v
npm -v
openclaw --help
curl --version
```

### Step 2：初始化 OpenClaw

```bash
openclaw status
```

若未初始化，按标准方式完成初始化。

### Step 3：检查 Gateway / Node

```bash
openclaw gateway status
openclaw status
```

若未运行：

```bash
openclaw gateway start
```

### Step 4：检查安全审计

```bash
openclaw security audit
```

至少处理以下问题：
- credentials 目录权限过宽
- 反向代理未配置 trusted proxies
- 多 gateway 并存

### Step 5：若启用 sandbox，验证 Docker

```bash
docker version
```

### Step 6：验证模型 Provider
执行一次最小连通验证。

### Step 7：验证 agent 最小闭环
验证内容：
- 普通消息回复
- 长 prompt 回复
- 若启用工具，再验证 tool calling

### Step 8：记录机器验收结果
每台机器都要记录：
- 机器名
- OpenClaw 版本
- Gateway 状态
- Node 状态
- Sandbox 状态
- Provider 状态
- 验收时间

---

## 11. 多机复制流程

新增一台机器时，统一按以下顺序：

1. 安装 OpenClaw
2. 初始化配置目录
3. 启动 gateway
4. 启动 node
5. 配置 provider
6. 校验安全审计
7. 校验 sandbox（如果启用）
8. 校验 agent 基础对话
9. 校验 agent 长上下文
10. 校验 tool calling（如果启用）
11. 完成验收并登记

只有通过验收的机器，才能加入正式集群。

---

## 12. 统一验收清单

每台正式机器上线前，逐条勾选：

### 基础运行
- [ ] `openclaw status` 正常
- [ ] `openclaw gateway status` 正常
- [ ] Dashboard 可访问
- [ ] Gateway reachable
- [ ] Node service running

### 安全
- [ ] 只有一个主 gateway
- [ ] `~/.openclaw/credentials` 权限正确
- [ ] 无重复 token 消费
- [ ] 无高危 security audit 项

### Sandbox（如启用）
- [ ] `docker version` 正常
- [ ] sandbox 可启动
- [ ] workspace 可写
- [ ] tool read/write 正常

### 模型
- [ ] provider 可连通
- [ ] 最小 prompt 正常
- [ ] 长 prompt 正常
- [ ] 无 context 参数不匹配

### Agent
- [ ] 普通消息正常
- [ ] tool calling 正常（如启用）
- [ ] 不出现卡在 toolUse 无法收尾的问题

---

## 13. 常见故障处理

### 13.1 Gateway reachable 失败
先查：
```bash
openclaw gateway status
openclaw status
```

然后重启：
```bash
openclaw gateway restart
```

### 13.2 Telegram / channel 冲突
症状：
- `409 conflict`
- 会话异常
- gateway 反复重启

处理：
- 检查是否有多个 gateway 同时使用同一 token
- 保留一个主 gateway
- 停掉其余实例

### 13.3 Sandbox 不可用
症状：
- 找不到 docker
- workspace 只读

处理顺序：
1. 先解决 Docker CLI / daemon
2. 再校验 sandbox 配置
3. 最后再做 agent/tool 验证

### 13.4 Provider 上下文不兼容
症状：
- 长 prompt 报 context length 错误
- agent/tool 流程异常中断

处理：
- 收敛 `contextWindow`
- 收敛 `maxTokens`
- 调整 OpenAI 兼容参数
- 重新做最小 prompt + 长 prompt 验证

---

## 14. 正式运维建议

### 灰度原则
- 所有新配置先上测试机
- 测试机通过后，再推进到 1 台正式机
- 观察稳定后再批量推开

### 变更原则
- 不在正式机上直接试错
- 不一边在线跑一边改核心配置
- 任何会影响 provider / sandbox / gateway 的变更，都先灰度

### 日志与验收
每次变更都记录：
- 变更时间
- 变更内容
- 影响机器
- 验证结果
- 回滚方式

---

## 15. 推荐输出物

为了后续真正批量扩机器，建议最终维护 3 份纯 OpenClaw 文档：

1. **多机部署 Runbook**
   - 就是本文档

2. **机器验收 Checklist**
   - 每台机器上线逐项勾选

3. **故障排查 SOP**
   - gateway / sandbox / provider / channel 四大类问题独立整理

---

## 16. 当前结论

后续正式扩机器，不应该再沿用带项目杂质的部署文档。

应该统一改成：
- **纯 OpenClaw 基线**
- **纯 Gateway / Node / Agent / Sandbox / Provider 验收**
- **纯多机复制流程**

这样测试机验证出来的东西，才能直接平移到正式机，而不会掺杂业务项目内容。
