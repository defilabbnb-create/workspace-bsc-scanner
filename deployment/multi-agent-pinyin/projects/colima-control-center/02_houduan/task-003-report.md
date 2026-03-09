# Task-003 报告 - 后端

## 改了什么
- 新增 `02_houduan/system_probe.py`
- 新增 `02_houduan/control_api.py`
- 新增 `02_houduan/status_schema.md`

## 为什么改
把后端直接收敛到 **FastAPI + 统一状态采集 + 低风险控制动作**，确保实现路径明确围绕 5 个核心痛点推进，而不是继续停留在文档层。

## 影响范围
- 为前端单文件 HTML 提供统一 REST API
- 为后续 ceshi 提供可验证的状态与控制接口骨架
- 当前 omxl / acceptance 仍有 TODO 占位，但接口契约已固定

## 如何回滚
1. 删除新增文件：
   - `02_houduan/system_probe.py`
   - `02_houduan/control_api.py`
   - `02_houduan/status_schema.md`
2. 恢复 task-003 开始前目录状态
