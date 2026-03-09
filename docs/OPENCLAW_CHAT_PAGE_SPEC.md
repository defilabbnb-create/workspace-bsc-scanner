# OpenClaw 聊天页交互流程

**更新时间**: 2026-03-09  
**目标**: 定义多机 Fleet 控制台中聊天页面的核心交互。  
**范围**: 仅面向 OpenClaw 多机聊天控制面。

---

## 1. 页面目标

聊天页解决的问题是：

**从一个地方，与任意一台 OpenClaw 机器上的 agent 对话。**

它不是普通 IM 页面，而是多机控制页面。

---

## 2. 核心交互目标

用户进入聊天页后，必须能快速完成：

1. 找到目标机器
2. 找到目标 agent
3. 进入目标 session
4. 发送消息
5. 看到工具调用状态
6. 判断是否卡住

---

## 3. 页面结构

推荐三栏结构：

### 左栏：机器与 agent 列表
展示：
- 主机
- 测试机
- 正式机
- 每台机器下的 agent 列表

每项显示：
- machine_name
- role
- online_status
- 当前 agent
- 最近活跃时间

### 中栏：会话列表
展示当前机器/agent 下的：
- 最近 session
- session_key
- 最近一条消息摘要
- 最近活跃时间
- 是否异常

### 右栏：聊天主区域
展示：
- 消息流
- tool use 过程
- tool result
- 最终 assistant 回复
- 输入框

---

## 4. 关键字段

### 机器维度
- `machine_name`
- `machine_role`
- `gateway_url`
- `online_status`

### agent 维度
- `agent_name`
- `current_model`
- `sandbox_enabled`
- `tool_status`
- `last_heartbeat`

### session 维度
- `session_key`
- `channel`
- `last_message_time`
- `message_preview`
- `session_status`

---

## 5. 会话状态定义

### `session_status`
建议取值：
- `active`
- `idle`
- `waiting_tool`
- `error`
- `stuck`

### 解释
- `active`：最近有正常交互
- `idle`：会话存在但当前无活动
- `waiting_tool`：正在等待工具执行或回灌
- `error`：会话执行出错
- `stuck`：长时间无收尾，疑似卡死

---

## 6. 标准交互流程

### 流程 1：进入聊天
1. 用户打开 Chat 页面
2. 左栏选择一台机器
3. 选择机器上的 agent
4. 中栏展示该 agent 最近 session
5. 点击 session 进入聊天

### 流程 2：新建会话
1. 选择机器
2. 选择 agent
3. 点击“新建会话”
4. 输入首条消息
5. 进入新 session

### 流程 3：发送消息
1. 在输入框输入内容
2. 发送到目标 machine + agent + session
3. 页面展示发送中状态
4. 展示 assistant 回复

### 流程 4：工具调用展示
若 agent 触发工具：
1. 在消息流中展示 `toolUse`
2. 展示工具名称
3. 展示工具执行状态
4. 展示 tool result
5. 最后展示 assistant 收尾

### 流程 5：卡住检测
若会话长时间停在：
- `toolUse`
- 无最终 assistant 回复

则页面标记为：
- `waiting_tool` 或 `stuck`

---

## 7. 页面必须显式展示的状态

聊天页不能只显示消息文本。
必须额外显示：

- 当前目标机器
- 当前 agent
- 当前 session key
- 当前模型
- 是否启用 sandbox
- 是否触发工具
- 是否卡在 tool 阶段
- 最近回复耗时

---

## 8. 操作能力建议

### MVP 必备
- 选择机器
- 选择 agent
- 查看最近 session
- 发送消息
- 查看回复
- 查看 tool use 状态

### 二阶段增强
- 搜索 session
- 过滤异常 session
- 一键查看最近报错
- 一键跳到该机器状态页
- 一键复制 session key
- 一键标记 stuck session

---

## 9. 异常提示设计

### 机器离线
提示：
- `Machine offline`
- 禁止继续发送消息

### Provider 异常
提示：
- `Provider unavailable`
- 建议跳转状态页

### Tool 卡住
提示：
- `Waiting for tool result`
- 超时后变成 `Session may be stuck`

### Session 损坏
提示：
- `Session error`
- 建议新建 session 或切换机器

---

## 10. 页面联动

聊天页要和状态页联动：
- 点击机器名，可跳转状态详情
- 发现 provider/sandbox 异常时，能直接跳到状态页
- 发现 stuck session 时，能联动日志与审计页

---

## 11. MVP 结论

聊天页第一版不需要做复杂群聊体验。

第一版只要把这几件事做好就够了：
- 找机器
- 找 agent
- 找 session
- 发消息
- 看 tool use
- 识别卡住

这就已经能支撑多测试机 + 主机 + 正式机的统一聊天入口。
