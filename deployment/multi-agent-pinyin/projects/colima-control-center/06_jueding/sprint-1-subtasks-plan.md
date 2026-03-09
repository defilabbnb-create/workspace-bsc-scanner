# Colima Control Center - Sprint-1 并行细分计划（chanpin）

## 结论
主方向不变，执行层升级为 **更细粒度的结构化并行**。
目标不是盲目加 worker，而是把当前 `task-006 / task-007 / task-008` 拆成 **可并行、低冲突、可收敛** 的子任务。

---

## 并行原则
1. **122b 负责所有代码主任务**
2. **同一时间一个子任务只改一组明确文件**
3. **共享文件必须有主责任人**，避免多人同时改同一核心文件
4. **chanpin 只负责拆分 / 派发 / 收敛，不直接写业务代码**
5. **测试后置，但测试准备可以前置**

---

## 任务拆分

### Task-006A
- **task_id**: task-006A
- **role**: houduan
- **objective**: 在 `system_probe.py` 内补齐 alerts 聚合逻辑，定义健康分级与错误分类来源。
- **input_artifacts**:
  - `02_houduan/system_probe.py`
  - `02_houduan/status_schema.md`
  - `04_ceshi/test-report.md`
- **output_artifacts**:
  - `02_houduan/system_probe.py`
  - `02_houduan/alerts_rules.md`
  - `02_houduan/task-006A-report.md`
- **file_ownership**:
  - 主改：`02_houduan/system_probe.py`
  - 独占：`02_houduan/alerts_rules.md`
- **next_step**: 提交 alerts 聚合与错误分类基础能力。

### Task-006B
- **task_id**: task-006B
- **role**: houduan
- **objective**: 在 `control_api.py` 内补齐 overview / health 的稳定返回策略、控制接口错误降级与 cache/refresh 交互闭环。
- **input_artifacts**:
  - `02_houduan/control_api.py`
  - `02_houduan/status_schema.md`
  - `02_houduan/system_probe.py`
- **output_artifacts**:
  - `02_houduan/control_api.py`
  - `02_houduan/task-006B-report.md`
- **file_ownership**:
  - 主改：`02_houduan/control_api.py`
- **next_step**: 提交 API 降级与稳定性收口结果。

### Task-007A
- **task_id**: task-007A
- **role**: qianduan
- **objective**: 完成 Dashboard 的 alerts 卡片、异常高亮、联调态提示。
- **input_artifacts**:
  - `03_qianduan/index.html`
  - `03_qianduan/components.md`
  - `02_houduan/status_schema.md`
- **output_artifacts**:
  - `03_qianduan/index.html`
  - `03_qianduan/task-007A-report.md`
- **file_ownership**:
  - 主改区块：Dashboard / alert summary / status card highlight
- **next_step**: 提交首页异常可视化与联调态优化。

### Task-007B
- **task_id**: task-007B
- **role**: qianduan
- **objective**: 完成 Containers / Logs 侧的空态、错误态、日志抽屉与动作反馈优化。
- **input_artifacts**:
  - `03_qianduan/index.html`
  - `03_qianduan/components.md`
  - `02_houduan/status_schema.md`
- **output_artifacts**:
  - `03_qianduan/index.html`
  - `03_qianduan/components.md`
  - `03_qianduan/task-007B-report.md`
- **file_ownership**:
  - 主改区块：Containers / Logs Drawer / feedback state
- **next_step**: 提交容器操作体验与日志体验优化。

### Task-008A
- **task_id**: task-008A
- **role**: ceshi
- **objective**: 提前准备接口验收清单，覆盖 alerts / health / logs / acceptance / control action。
- **input_artifacts**:
  - `04_ceshi/test-plan.md`
  - `02_houduan/status_schema.md`
  - `06_jueding/sprint-1-practical-plan.md`
- **output_artifacts**:
  - `04_ceshi/test-plan.md`
  - `07_shigu/task-008A-ceshi-prep-report.md`
- **file_ownership**:
  - 主改：`04_ceshi/test-plan.md`
- **next_step**: 给正式联调验收准备好 checklist。

### Task-008B
- **task_id**: task-008B
- **role**: ceshi
- **objective**: 在 006A/006B/007A/007B 完成后执行浏览器级联调验收，给出 V1 演示版结论。
- **deps**:
  - `task-006A`
  - `task-006B`
  - `task-007A`
  - `task-007B`
  - `task-008A`
- **input_artifacts**:
  - `02_houduan/*`
  - `03_qianduan/*`
  - `04_ceshi/test-plan.md`
- **output_artifacts**:
  - `04_ceshi/test-report.md`
  - `07_shigu/task-008-ceshi-report.md`
- **next_step**: 输出通过/不通过结论与缺陷清单。

---

## 并行执行顺序
### 第 1 组并行
- `task-006A`
- `task-006B`
- `task-007A`
- `task-007B`
- `task-008A`

### 第 2 组后置
- `task-008B`

---

## 风险控制
- `index.html` 虽是共享文件，但前端必须按区块拆分提交，避免覆盖
- `system_probe.py` 与 `control_api.py` 明确分给不同后端子任务，避免后端内部互撞
- 若子任务修改共享契约，必须同步 `status_schema.md`
- 若某子任务超时，不阻塞其余平行子任务继续推进

## chanpin 判断
当前已经从“粗粒度并行”升级到“细粒度并行”，后续提速靠任务切面，不靠盲目叠人数。
