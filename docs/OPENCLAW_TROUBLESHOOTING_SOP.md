# OpenClaw 故障排查 SOP

**更新时间**: 2026-03-09  
**用途**: 统一处理多机 OpenClaw 部署中的常见故障。  
**范围**: 仅限 OpenClaw 自身，不包含业务项目排障。

---

## 1. 排障总原则

排障顺序必须固定，避免误判：

1. 先看 `openclaw status`
2. 再看 gateway / node 是否活着
3. 再看 provider 是否可连通
4. 再看 sandbox / tool calling
5. 最后才看 agent 行为

不要一上来就改配置。
先定位是哪一层坏了。

---

## 2. 基础体检命令

```bash
openclaw status
openclaw gateway status
openclaw security audit
```

如果需要更深排查：

```bash
openclaw security audit --deep
```

---

## 3. 故障分类

### A. Gateway 故障
典型症状：
- Dashboard 打不开
- `Gateway reachable` 失败
- `openclaw status` 显示 unreachable

#### 处理步骤
1. 检查 gateway 状态
   ```bash
   openclaw gateway status
   ```
2. 重启 gateway
   ```bash
   openclaw gateway restart
   ```
3. 再次检查
   ```bash
   openclaw status
   ```
4. 检查是否有多个 gateway 冲突
5. 检查服务是否反复重启

#### 结论判断
- 若重启后恢复：记录一次瞬时故障
- 若仍失败：进入服务层/端口层排查

---

### B. Node 故障
典型症状：
- Gateway 在，但 Node service 不在
- Agent 无法正常执行

#### 处理步骤
1. `openclaw status` 查看 node 状态
2. 确认 node service 是否 loaded / running
3. 若异常，先恢复 node 服务，再做 agent 验证

#### 注意
Node 没恢复前，不要误判为 provider 或 agent 故障。

---

### C. Channel 冲突
典型症状：
- Telegram `409 conflict`
- gateway 被中断
- session/transcript 异常
- 聊天页面像“丢会话”

#### 根因高频项
- 多个 gateway 同时使用同一个 bot token
- 同一台机器残留多个常驻 gateway
- 多套配置目录同时在线

#### 处理步骤
1. 确认机器上只有一个主 gateway
2. 确认只有一套正式运行配置
3. 停掉多余 gateway
4. 再次验证 channel 状态

#### 处理目标
- 每个 token 只对应一个实际消费者

---

### D. Provider 连通失败
典型症状：
- agent 不回复
- 请求超时
- provider 连接失败
- 模型服务不返回

#### 处理步骤
1. 先确认 `baseUrl` 是否正确
2. 确认模型服务是否在线
3. 做最小请求验证
4. 再做长 prompt 验证

#### 高危误区
- 不要把 provider 故障误判成 gateway 故障
- 不要只测短 prompt 就宣布通过

---

### E. Provider 上下文不兼容
典型症状：
- `The number of tokens to keep from the initial prompt is greater than the context length`
- 长 prompt 失败
- tool 流程中断

#### 根因
- 配置的 `contextWindow` 高于模型服务真实能力
- `maxTokens` 配置过高
- OpenAI 兼容参数不匹配

#### 处理步骤
1. 收敛 `contextWindow`
2. 收敛 `maxTokens`
3. 校准兼容参数
4. 重测最小 prompt
5. 重测长 prompt
6. 再测 tool calling

#### 结论
这类问题优先归类为 provider 参数兼容问题，不是 sandbox 基础设施问题。

---

### F. Sandbox 不可用
典型症状：
- `docker` 不存在
- sandbox 无法创建
- agent 无法进入 sandbox

#### 处理步骤
1. 先验证 Docker
   ```bash
   docker version
   ```
2. 若 Docker 不可用，先修 Docker
3. 再核对 sandbox 配置
4. 再验证 agent/tool

#### 原则
Docker 没通之前，不继续排 OpenClaw 上层逻辑。

---

### G. Sandbox 工作区只读
典型症状：
- `Sandbox path is read-only; cannot create directories: /workspace`
- 工具无法写文件

#### 处理步骤
1. 检查 `workspaceAccess`
2. 设置为可写
3. 重建 sandbox
4. 验证 `/workspace` 是否真正 RW

#### 结论
这类问题属于 sandbox 挂载/权限问题，不是 agent 逻辑问题。

---

### H. Tool Calling 卡死或不收尾
典型症状：
- agent 进入 `toolUse`
- 工具可能触发了，但没有最终 assistant 收尾
- 文件未落盘或回复未结束

#### 排查顺序
1. 先看 tool 是否真实执行
2. 再看 tool result 是否回灌
3. 再看 assistant 是否进入收尾阶段
4. 再判断是 provider 兼容、sandbox、还是 agent 执行链问题

#### 原则
不要只看到 `toolUse` 就判定“工具正常”。
闭环标准是：
- 工具执行成功
- 结果回灌成功
- assistant 最终完成回复

---

### I. 安全审计告警
典型问题：
- credentials 目录权限过宽
- trusted proxies 未配置
- 其他部署风险项

#### 处理步骤
1. 执行
   ```bash
   openclaw security audit
   ```
2. 逐项处理 critical
3. 再处理 warn
4. info 留作记录

#### 原则
正式机不能带 critical 上线。

---

## 4. 标准排障流程图

```text
openclaw status
  ↓
Gateway / Node 是否正常
  ↓
Provider 是否连通
  ↓
长 prompt 是否正常
  ↓
Sandbox 是否正常
  ↓
Tool calling 是否闭环
  ↓
Channel 是否冲突
  ↓
安全审计是否通过
```

---

## 5. 故障处理记录模板

每次故障处理后都记录：

```text
Time:
Machine:
Layer: gateway / node / provider / sandbox / tool / channel / audit
Symptom:
Root Cause:
Action:
Result:
Need Follow-up:
```

---

## 6. 升级与变更规则

### 灰度顺序
1. 测试机先改
2. 一台正式机灰度
3. 稳定后再全量推开

### 禁止项
- 禁止所有正式机同时改 provider 参数
- 禁止边在线跑边热改 sandbox 关键配置
- 禁止不记录就直接改 gateway / channel 配置

---

## 7. 最终原则

所有 OpenClaw 故障，最终都归到一层：
- Gateway
- Node
- Provider
- Sandbox
- Tool calling
- Channel
- Security

先分层，再处理。
不要混排，不要盲改。
