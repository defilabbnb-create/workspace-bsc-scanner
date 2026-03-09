# Ownership Map - Colima Control Center

## 目标
避免并行执行时多人同时改同一核心文件，降低返工与 merge 成本。

## 文件所有权

### 后端
- `02_houduan/system_probe.py`
  - owner: `task-006A / houduan`
  - scope: alerts 聚合、错误分类、安全包装器、overview/health 子探针稳定性
- `02_houduan/control_api.py`
  - owner: `task-006B / houduan`
  - scope: API 接口、refresh/cache 闭环、alerts API、控制接口降级
- `02_houduan/alerts_rules.md`
  - owner: `task-006A / houduan`
- `02_houduan/status_schema.md`
  - owner: `chanpin + houduan`
  - rule: 只有接口契约变更时才允许更新

### 前端
- `03_qianduan/index.html#dashboard-alerts`
  - owner: `task-007A / qianduan`
  - scope: alerts summary、overview cards highlight、联调态提示
- `03_qianduan/index.html#containers-logs`
  - owner: `task-007B / qianduan`
  - scope: containers list、日志抽屉、空态/错误态、action feedback
- `03_qianduan/components.md`
  - owner: `task-007B / qianduan`
  - rule: 仅在组件职责变化时更新

### 测试
- `04_ceshi/test-plan.md`
  - owner: `task-008A / ceshi`
- `04_ceshi/test-report.md`
  - owner: `task-008B / ceshi`

## Merge Gate
1. 不允许两个运行中的任务同时拥有同一文件的主写权限
2. 若必须共享文件，必须按区块切分 owner scope
3. 契约文件变更必须先回写 `status_schema.md`
4. 未通过测试，不得进入 `verified`
