# STATE.md

## 当前主线
P0 主线：multi-agent-pinyin 并行 manifest 调度闭环已稳定；当前环境基线已收敛为 **Colima 12C/24G/100G + 宿主机 omxl-only**，后续以此为默认运行底座。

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
- `bash deployment/multi-agent-pinyin/scripts/zongkong_dispatch.sh accept` 已再次通过，结果：`[acceptance] demo-project minimum loop PASS`
- Colima Control Center 当前阶段：
  - `task-006A` done (`73c20ccb`)
  - `task-006B` done (`8c572a40`)
  - `task-007A` done (`b6da89ec`)
  - `task-007B` done (`b6da89ec`)
  - `task-008C` 已由 safe rerun 完成，待总控同步后解锁 `task-008B`

## 当前 blocker
- 主链无功能 blocker
- 剩余 blocker 主要是全仓仍有大量无关脏文件与旧文档/旧脚本命名残留，不应混入当前主线
- 当前需要先把 `task-008C` 的完成结果写回协议文件，再派发 `task-008B`

## 下一步
1. 同步 `task-008C` 完成态到协议文件
2. 解锁并派发 `task-008B` 浏览器级联调验收
3. 保持验收门：`bash deployment/multi-agent-pinyin/scripts/zongkong_dispatch.sh accept`

## 本轮只应关注文件
- `STATE.md`
- `deployment/multi-agent-pinyin/projects/colima-control-center/07_shigu/defects.json`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/task_state.json`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/dispatch_queue.json`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/dispatch_runtime.json`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/acceptance_receipts.json`
- `deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding/task_events.jsonl`
- `deployment/multi-agent-pinyin/projects/colima-control-center/07_shigu/watchdog_report.md`
