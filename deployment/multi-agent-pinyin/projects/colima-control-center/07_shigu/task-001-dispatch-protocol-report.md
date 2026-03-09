# Task-001 追加报告 - chanpin / team loop hardening

## 结论
已经把原先“能派单、能 ACK、能 watchdog”的协议，继续打磨成更像团队协作闭环的版本。

本轮补上的不是执行细节，而是 **失败回流与复验闸门**。

## 本轮新增
- `06_jueding/team_playbook.md`

## 本轮升级
- `06_jueding/dispatch_protocol.md`

## 新增的关键能力
### 1. 验收失败回流
新增状态：
- `failed_in_verification`
- `needs_redispatch`
- `ready_for_retest`

让链路从：
- 派单 -> 执行 -> done

升级成：
- 派单 -> 执行 -> done -> ceshi 验收 -> 失败回流 -> repair task -> retest -> verified

### 2. `ceshi` 从测试员升级为缺陷分诊官
要求 `ceshi` 失败时输出：
- severity
- repro
- impacted scope
- owner suggestion
- blocker
- recommended redispatch

### 3. `chanpin` 从派单员升级为收口人
要求 `chanpin` 收到失败报告后：
- 标记原任务 `failed_in_verification`
- 创建 repair task
- 指定 owner role
- 决定是否 blocker
- 指定复验人

### 4. verified 闸门补硬
只有：
- commit 存在
- 自检通过
- `ceshi` 通过
- 无 blocker
- 契约同步完成

才允许进入 `verified`

## 当前判断
现在这套角色协作已经不只是“有人派、有人干、有人看”，而是开始具备：
- 可回流
- 可复验
- 可封口

但仍要等 `task-008A / task-008B` 真正跑通一次，才能证明闭环在实战里成立。
