# OpenClaw 机器验收 Checklist

**更新时间**: 2026-03-09  
**用途**: 新机器部署完成后，按此清单逐项验收，只有全部通过才能纳入正式机群。  
**范围**: 仅适用于纯 OpenClaw 部署，不包含任何业务项目检查项。

---

## 1. 机器基础信息

- [ ] 机器名称已登记
- [ ] 机器用途已登记（主机 / 测试机 / 正式机）
- [ ] 操作系统版本已登记
- [ ] Node 版本已登记
- [ ] OpenClaw 版本已登记
- [ ] 验收时间已登记
- [ ] 验收人已登记

记录模板：

```text
Machine Name:
Role:
OS:
Node:
OpenClaw:
Check Time:
Owner:
```

---

## 2. OpenClaw 基础运行

- [ ] `openclaw --help` 正常
- [ ] `openclaw status` 正常返回
- [ ] `openclaw gateway status` 正常返回
- [ ] Gateway reachable
- [ ] Dashboard 可访问
- [ ] Gateway service running
- [ ] Node service running

验证命令：

```bash
openclaw --help
openclaw status
openclaw gateway status
```

---

## 3. 配置与目录

- [ ] `~/.openclaw` 已创建
- [ ] `~/.openclaw/openclaw.json` 已存在
- [ ] `~/.openclaw/credentials` 已存在
- [ ] credentials 目录权限正确（建议 700）
- [ ] 未发现异常的重复配置目录

验证命令：

```bash
ls -la ~/.openclaw
ls -ld ~/.openclaw/credentials
chmod 700 ~/.openclaw/credentials
```

---

## 4. 单机控制面约束

- [ ] 机器上只有一个主 gateway
- [ ] 没有重复 gateway 抢同一 channel token
- [ ] 没有多套 OpenClaw 常驻配置相互冲突
- [ ] 没有异常的重复 LaunchAgent / service

验证建议：

```bash
openclaw gateway status
openclaw status
```

人工确认：
- 是否只保留一个主 gateway
- 是否只有一套正式运行态配置

---

## 5. 安全审计

- [ ] `openclaw security audit` 已执行
- [ ] 无 critical
- [ ] warn 已确认可接受或已处理
- [ ] credentials 权限问题已处理
- [ ] 若经反向代理暴露，trusted proxies 已配置

验证命令：

```bash
openclaw security audit
openclaw security audit --deep
```

---

## 6. Provider / 模型连通

- [ ] provider 已配置
- [ ] `baseUrl` 正确
- [ ] model id 正确
- [ ] `contextWindow` 已收敛到真实能力
- [ ] 最小 prompt 测试通过
- [ ] 长 prompt 测试通过

验收要求：
- 不能只测短消息
- 必须测一轮长 prompt
- 不能出现 context 长度不兼容错误

---

## 7. Agent 基础能力

- [ ] agent 可正常回复最小消息
- [ ] agent 可正常回复长消息
- [ ] session 正常创建
- [ ] session 不异常损坏
- [ ] transcript 正常写入

建议测试：
- 最小 prompt
- 长 prompt
- 连续两轮问答

---

## 8. Tool Calling（如启用）

- [ ] tool use 能触发
- [ ] tool result 能正常回灌
- [ ] assistant 能正常收尾
- [ ] 不会卡在 `toolUse`
- [ ] 文件读写闭环正常

重点关注：
- 不只是触发工具
- 要确认工具执行后，agent 能完整结束回复

---

## 9. Sandbox（如启用）

- [ ] `docker version` 正常
- [ ] sandbox.mode 配置正确
- [ ] sandbox.workspaceAccess 配置正确
- [ ] sandbox 能创建成功
- [ ] `/workspace` 可写
- [ ] sandbox 内 tool read/write 正常

常见失败信号：
- Docker 不存在
- `/workspace` 只读
- 工具执行后无结果回灌

---

## 10. Channel（如启用 Telegram 等）

- [ ] channel 状态正常
- [ ] token 只被当前主 gateway 使用
- [ ] 不出现 409 conflict
- [ ] 可正常收消息
- [ ] 可正常发消息

---

## 11. 日志与可观测性

- [ ] 能找到 gateway 日志路径
- [ ] 能找到 node 日志路径
- [ ] 出错时可快速定位日志
- [ ] 最近无重复异常重启

建议命令：

```bash
openclaw status
openclaw gateway status
```

必要时配合系统日志与 service 日志检查。

---

## 12. 最终准入结论

### 通过标准
- [ ] 基础运行通过
- [ ] 安全审计通过
- [ ] Provider 连通通过
- [ ] Agent 基础能力通过
- [ ] Tool calling 通过（如启用）
- [ ] Sandbox 通过（如启用）
- [ ] Channel 通过（如启用）

### 验收结果
- [ ] 通过，可加入正式机群
- [ ] 不通过，退回整改

### 备注

```text
Issues:
Actions:
Recheck Time:
Final Decision:
```
