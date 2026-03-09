#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT_ROOT="$ROOT/projects/demo-project"
LOG_DIR="$PROJECT_ROOT/07_shigu"
mkdir -p \
  "$PROJECT_ROOT/01_sheji" \
  "$PROJECT_ROOT/02_houduan" \
  "$PROJECT_ROOT/03_qianduan" \
  "$PROJECT_ROOT/04_ceshi" \
  "$PROJECT_ROOT/06_jueding" \
  "$PROJECT_ROOT/07_shigu" \
  "$LOG_DIR"

run_role() {
  local container="$1"
  local prompt="$2"
  local log_name="$3"
  echo "[demo-flow] running ${container} -> ${log_name}"
  docker exec "$container" bash -lc "openclaw agent --local --agent main --json --timeout 180 -m $(printf '%q' "$prompt")" | tee "$LOG_DIR/$log_name"
}

CHANPIN_PROMPT=$(cat <<'EOF'
你是 chanpin。项目路径是 /workspace/projects/demo-project 。
根据 00_xuqiu/login.md 生成最小交付决策与任务拆解。
要求：
1. 写入 /workspace/projects/demo-project/01_sheji/login-flow.md
2. 写入 /workspace/projects/demo-project/06_jueding/task-001-plan.md
3. 不要修改 tasks/task-001.json
4. 最终只回复一句：CHANPIN-DONE
EOF
)

HOUDUAN_PROMPT=$(cat <<'EOF'
你是 houduan。项目路径是 /workspace/projects/demo-project 。
读取：
- /workspace/projects/demo-project/00_xuqiu/login.md
- /workspace/projects/demo-project/01_sheji/login-flow.md
- /workspace/projects/demo-project/tasks/task-001.json

要求：
1. 实现 /workspace/projects/demo-project/02_houduan/login_api.py
   - 提供一个最小登录函数或最小 HTTP handler 示例
   - 账号 admin / 密码 123456 时返回 success=true
   - 否则返回 success=false 和错误信息
2. 写入 /workspace/projects/demo-project/02_houduan/task-001-report.md
   内容包含：改了什么、为什么改、影响范围、如何回滚
3. 最终只回复一句：HOUDUAN-DONE
EOF
)

QIANDUAN_PROMPT=$(cat <<'EOF'
你是 qianduan。项目路径是 /workspace/projects/demo-project 。
读取：
- /workspace/projects/demo-project/00_xuqiu/login.md
- /workspace/projects/demo-project/01_sheji/login-flow.md

要求：
1. 实现 /workspace/projects/demo-project/03_qianduan/login_page.html
   - 包含用户名输入框
   - 包含密码输入框
   - 包含登录按钮
   - 包含调用 /api/login 的最小 fetch 示例
   - 页面风格简洁，暗色背景
2. 写入 /workspace/projects/demo-project/03_qianduan/task-001-report.md
   内容包含：页面变更、交互变化、依赖接口、验收方法
3. 最终只回复一句：QIANDUAN-DONE
EOF
)

CESHI_PROMPT=$(cat <<'EOF'
你是 ceshi。项目路径是 /workspace/projects/demo-project 。
读取并检查：
- /workspace/projects/demo-project/00_xuqiu/login.md
- /workspace/projects/demo-project/02_houduan/login_api.py
- /workspace/projects/demo-project/02_houduan/task-001-report.md
- /workspace/projects/demo-project/03_qianduan/login_page.html
- /workspace/projects/demo-project/03_qianduan/task-001-report.md

要求：
1. 写入 /workspace/projects/demo-project/04_ceshi/task-001-test-report.md
2. 测试报告必须包含：版本、范围、步骤、结果、缺陷、复测结论
3. 验收标准：
   - 前端存在登录表单
   - 前端包含 /api/login 调用
   - 后端存在登录接口示例
   - 成功/失败分支都已覆盖说明
4. 若通过，在报告中明确写 PASS
5. 最终只回复一句：CESHI-DONE
EOF
)

run_role worker-chanpin "$CHANPIN_PROMPT" chanpin.json

PROJECT_ROOT="$PROJECT_ROOT" python3 - <<'PY'
import json, os, pathlib
p = pathlib.Path(os.environ['PROJECT_ROOT']) / 'tasks' / 'task-001.json'
data = json.loads(p.read_text())
data['status'] = 'in_progress'
data['next_step'] = 'handoff_houduan_qianduan'
data['updated_at'] = '2026-03-10T02:55:00+08:00'
p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
PY

run_role worker-houduan "$HOUDUAN_PROMPT" houduan.json
run_role worker-qianduan "$QIANDUAN_PROMPT" qianduan.json
run_role worker-ceshi "$CESHI_PROMPT" ceshi.json

PROJECT_ROOT="$PROJECT_ROOT" python3 - <<'PY'
import json, os, pathlib
project_root = pathlib.Path(os.environ['PROJECT_ROOT'])
p = project_root / 'STATUS.json'
data = json.loads(p.read_text())
data['status'] = 'ready_for_review'
data['current_stage'] = 'qa_completed'
data['updated_at'] = '2026-03-10T02:56:00+08:00'
p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

t = project_root / 'tasks' / 'task-001.json'
task = json.loads(t.read_text())
task['status'] = 'done'
task['next_step'] = 'ready_for_review'
task['updated_at'] = '2026-03-10T02:56:00+08:00'
t.write_text(json.dumps(task, ensure_ascii=False, indent=2) + '\n')
PY

echo "[demo-flow] done"
