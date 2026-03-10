# Team Playbook - Colima Control Center

## 团队目标
让 `chanpin / houduan / qianduan / ceshi` 不是各干各的，而是形成稳定可复验、可回流、可持续变强的团队闭环。

## 标准主链路
1. `chanpin` 产出 task pack 并定义 owner scope
2. 执行角色 ACK 接单
3. 执行角色提交 `running_proof`
4. 执行角色提交产物 + 验证 + commit + delivery package
5. `ceshi` 验收
6. 通过则 `verified`
7. 失败则缺陷回流，由 `chanpin` 再派单

## 失败回流链路
1. `ceshi` 发现问题
2. 产出结构化 defect
3. `chanpin` 判定 owner_role 与 failure_type
4. 生成 repair task
5. repair task 完成后回到 `ready_for_retest`
6. `ceshi` 再次复验

## repair task 命名
- 后端修复：`task-006C`, `task-006D`...
- 前端修复：`task-007C`, `task-007D`...
- 测试复验：`task-008C`, `task-008D`...

## Task Pack 模板
每次派工必须明确：
- `goal`
- `in_scope`
- `out_of_scope`
- `owner_scope`
- `input_files`
- `required_outputs`
- `validation_minimum`
- `handoff_to`
- `failure_route`

## Running Proof 模板
执行角色进入 running 后必须回答：
- 我要改哪些文件
- 首轮验证怎么做
- 当前 blocker 是什么
- 是否存在越界风险

## Delivery Package 模板
### 执行角色交付
- changed_files
- validation_commands
- validation_result
- commit_hash
- remaining_risks
- retest_required
- delivery_package_complete

### `ceshi` 交付
- pass_or_fail
- failed_cases
- severity_summary
- owner_suggestions
- blocker
- redispatch_recommendations
- failure_type

## 协议文件写入守则
- 协议文件更新优先走 `06_jueding/protocol_safe_writer.py`
- 不允许执行单元直接把 JSON 对象传给 `write.content`
- 写 JSON / JSONL 时必须显式序列化
- 若协议写入失败，必须定性为执行链路问题，而不是业务问题

## 缺陷分类（Defect Taxonomy）
- `business_logic_failure`
- `contract_mismatch`
- `execution_chain_failure`
- `protocol_tooling_failure`

## 四角色优秀标准
### `chanpin`
- 任务包清晰
- 风险提前暴露
- 回流判断准确
- verified 闸门稳

### `houduan`
- 契约稳定
- 降级稳定
- 错误可诊断
- 命令执行可审计

### `qianduan`
- 状态表达密
- 操作反馈快
- 空错载完整
- 不发明后端字段

### `ceshi`
- 用例覆盖全
- 缺陷结构化
- owner 建议准
- blocker 判断稳

## 何时并行
允许并行：
- owner scope 完全分离
- 共享文件已按区块切分
- 契约已经冻结

禁止并行：
- 同一核心文件双写
- 接口契约未稳定时前后端同时扩字段
- 测试任务和修复任务同时修改同一测试报告

## `ceshi` 缺陷分诊模板
必须至少包含：
- failure summary
- failure_type
- severity（P0/P1/P2）
- repro steps
- impacted scope
- owner suggestion
- release blocking or not
- recommended redispatch task

## `chanpin` 再派单规则
收到缺陷后必须回答 4 个问题：
1. 是后端问题、前端问题，还是需求/协议问题？
2. 是否阻断当前里程碑？
3. 是否需要新 repair task？
4. 修完后由谁复验？

## SearXNG research layer
### 总原则
- 先本地，后外网
- 搜索增强决策，不替代本地事实
- 关键结论必须回写本地文档
- 至少 2 个独立高质量来源支撑关键架构结论

### 四角色固定搜索模版
#### `chanpin`
- `multi-agent orchestration watchdog retry dead letter queue release gate defect triage best practices`

#### `houduan`
- `FastAPI control API error envelope retry degrade background task subprocess best practices`

#### `qianduan`
- `operations dashboard alerts empty error loading drawer action feedback UX best practices`

#### `ceshi`
- `test plan checklist defect triage release gate blocker severity template operations dashboard`

### 搜索结果优先级
1. 官方文档
2. GitHub / issue / discussion
3. RFC / 规范
4. 高质量技术博客
5. 其他社区内容

## 升级规则
### 直接 blocker
以下情况直接 blocker：
- 核心接口不可用
- 健康总览失真
- 控制动作高风险误触发
- acceptance 无法稳定执行
- 关键日志不可读

### 允许带病推进
以下情况可记风险继续：
- 文案不统一
- 非核心视觉瑕疵
- 非阻断性提示不足
- 可恢复的空态表现问题

## Dead-letter lane
以下任务不回主线成功池，进入失败池待回流：
- `dispatch_timeout`
- `accepted_but_idle`
- `stalled`
- `invalid_completion`
- `failed_in_verification`
- `protocol_write_failure`
- `tool_validation_failure`

## 团队原则
- `chanpin` 负责收口，不甩锅
- `houduan` / `qianduan` 负责收敛，不越界
- `ceshi` 负责裁判，不代修
- 所有结论必须可追溯到文件、事件、commit
- 没有 task pack 不派工
- 没有 running proof 不算稳定开工
- 没有 delivery package 不算正式完成
