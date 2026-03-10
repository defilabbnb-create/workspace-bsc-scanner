# STATE.md

## 当前主线
P0 主线：修复 Colima Control Center 控制面失职问题，把 `task_events.jsonl -> control-plane reconcile -> verified / queue cleanup / report regeneration` 做成正式闭环，避免 `ceshi` 已汇报 pass 但 `chanpin/autopilot` 仍残留旧状态。

## 当前状态
- Colima 已完成资源升配并重启生效：
  - `cpu: 12`
  - `memory: 24GiB`
  - `disk: 100GiB`
- 当前 Docker context 仍指向 `colima`
- 当前 worker 容器已自动恢复：
  - `worker-chanpin`
  - `worker-sheji`
  - `worker-houduan`
  - `worker-qianduan`
  - `worker-ceshi`
- 当前本地模型服务基线已统一为：
  - 宿主机 `oMLX / omxl`
  - `http://127.0.0.1:8000/v1`
  - 容器侧访问：`http://host.docker.internal:8000/v1`
- `deployment/multi-agent-pinyin` 当前配置已完成 provider 收口：
  - provider：`omxl`
  - primary model：`omxl/Qwen3.5-122B-A10B-MLX-9bit-finetuned`
- `task-008B` 真实事件流已通过：`task_complete(pass)` at `2026-03-10T09:13:41+08:00`
- 当前故障不在业务面，而在控制面：
  - `task_state.json` 仍显示 `task-008B = dispatched`
  - `dispatch_runtime.json` 仍保留 `active_runs`
  - `dispatch_queue.json` 仍残留 `task-008B`
  - `acceptance_receipts.json` 仍是 `accepted`
  - `watchdog_report.md` 仍是旧快照并误报 `accepted_but_idle`

## 当前 blocker
- 主链 blocker 已收敛为 **chanpin/autopilot control-plane failure**
- 需要建立：
  1. `task_events.jsonl` 作为唯一事实源
  2. `chanpin/autopilot` 独占状态收口
  3. `progress_summary.py --reconcile` 自动抹平状态
  4. `chanpin_autopilot.py` 自动执行 verified gate / atomic reconcile / report regeneration / next dispatch
- 仓库仍很脏，本轮必须精准改动与精准提交

## 下一步
1. 更新 `dispatch_protocol.md` 明确 Control Plane / Data Plane 绝对读写隔离
2. 更新 `team_playbook.md` 明确 `ceshi` 只汇报，`chanpin` 独占收口
3. 重写 `progress_summary.py`，支持 `--summary / --reconcile`
4. 新增 `chanpin_autopilot.py`
5. 用 `task-008B` 真实 pass 事件验证自动 reconcile
6. 精准提交本轮目标文件

## 本轮只应关注文件
- `STATE.md`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/dispatch_protocol.md`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/team_playbook.md`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/progress_summary.py`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/chanpin_autopilot.py`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/task_state.json`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/dispatch_queue.json`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/dispatch_runtime.json`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/acceptance_receipts.json`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/task_events.jsonl`
- `deployment/multi-agent-pinyin/projects/colima-control-center/07_shigu/watchdog_report.md`
