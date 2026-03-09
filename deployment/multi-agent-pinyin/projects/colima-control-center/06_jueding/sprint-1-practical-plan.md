# Colima Control Center - 实战任务排期（Sprint-1）

## 结论
进入实战阶段，当前不再讨论技术方向，直接围绕“把骨架拉到可用控制台”推进。

---

## Task-006
- **task_id**: task-006
- **role**: houduan
- **objective**: 把 FastAPI 后端从可联调骨架推进到稳定可用版，补齐 alerts 聚合、真实异常分类、稳定常驻启动与日志/acceptance 错误降级。
- **input_artifacts**:
  - `02_houduan/system_probe.py`
  - `02_houduan/control_api.py`
  - `02_houduan/status_schema.md`
  - `04_ceshi/test-report.md`
- **output_artifacts**:
  - `02_houduan/system_probe.py`
  - `02_houduan/control_api.py`
  - `02_houduan/alerts_rules.md`
  - `02_houduan/task-006-report.md`
- **next_step**: 实现 alerts 聚合与稳定启动策略，输出结构化错误分类。

## Task-007
- **task_id**: task-007
- **role**: qianduan
- **objective**: 把单文件前端推进到真实可演示版，补齐 alerts 卡片、异常高亮、空态/错误态、联调态提示、日志抽屉优化。
- **input_artifacts**:
  - `03_qianduan/index.html`
  - `03_qianduan/components.md`
  - `02_houduan/status_schema.md`
  - `04_ceshi/test-report.md`
- **output_artifacts**:
  - `03_qianduan/index.html`
  - `03_qianduan/components.md`
  - `03_qianduan/task-007-report.md`
- **next_step**: 完成前端真实联调与高密度异常展示优化。

## Task-008
- **task_id**: task-008
- **role**: ceshi
- **objective**: 对 FastAPI 与单文件前端做浏览器级联调验收，给出是否可进入 V1 演示版的结论。
- **input_artifacts**:
  - `02_houduan/*`
  - `03_qianduan/*`
- **output_artifacts**:
  - `04_ceshi/test-report.md`
  - `07_shigu/task-008-ceshi-report.md`
- **next_step**: 验证接口、页面、操作链路、日志链路、acceptance 链路。

---

## Sprint-1 目标
1. 后端稳定可跑
2. 前端真实可看
3. Alerts 可见
4. 日志可查
5. Acceptance 可回显
6. 给出能否进入演示版结论
