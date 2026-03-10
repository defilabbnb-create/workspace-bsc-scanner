# Release Gate - Colima Control Center

## 目标
把 `verified` 从主观判断升级为可评分、可审计、可复验的发布闸门。

## 评分维度
总分 100，低于 80 不允许进入 `verified`。

### 1. 契约稳定（20）
- 接口字段稳定
- `status_schema.md` 已同步
- 无前后端字段漂移

### 2. 验证完整（20）
- 有最小验证命令
- 验证结果明确可读
- 非口头“已验证”

### 3. 缺陷关闭（20）
- blocker 已关闭
- 关联 defect 已回流收口
- 无悬空 repair task

### 4. 风险清晰（20）
- remaining_risks 已列出
- blocker / non-blocker 已区分
- 可带病推进项已明确

### 5. 交付可复现（20）
- 有 commit hash
- 有 changed_files
- 有 delivery package
- 可由他人复验

## Gate 结果
- `90-100`: 可直接 `verified`
- `80-89`: 可 `verified`，但需显式记录 remaining_risks
- `<80`: 不允许 `verified`，回流或补验证

## Gate 检查清单
- [ ] task pack 完整
- [ ] ACK 已记录
- [ ] running proof 已记录
- [ ] delivery package 完整
- [ ] commit hash 有效
- [ ] validation result 清晰
- [ ] defects 已归档
- [ ] blocker 已判断
- [ ] 契约文件已同步（如适用）

## 典型不放行场景
- 只有 ACK，没有 running proof
- 只有“已完成”，没有 delivery package
- `ceshi` 未验收
- schema 改了但没同步 `status_schema.md`
- 还有 blocker defect 未关闭
