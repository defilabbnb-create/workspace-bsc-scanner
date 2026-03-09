#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT_ROOT="$ROOT/projects/demo-project"
LOG_DIR="$PROJECT_ROOT/07_shigu"
ROUTING_FILE="$PROJECT_ROOT/06_jueding/task-routing.json"
mkdir -p \
  "$PROJECT_ROOT/01_sheji" \
  "$PROJECT_ROOT/02_houduan" \
  "$PROJECT_ROOT/03_qianduan" \
  "$PROJECT_ROOT/04_ceshi" \
  "$PROJECT_ROOT/06_jueding" \
  "$PROJECT_ROOT/07_shigu" \
  "$LOG_DIR"

reset_role_sessions() {
  local container="$1"
  echo "[demo-flow] reset sessions for ${container}"
  docker exec "$container" bash -lc 'rm -f /state/agents/main/sessions/*.jsonl /state/agents/main/sessions/sessions.json 2>/dev/null || true; mkdir -p /state/agents/main/sessions'
}

run_role() {
  local container="$1"
  local prompt="$2"
  local log_name="$3"
  local role_name="$4"
  local session_id="${role_name}-$(date +%s)-$$-$RANDOM"
  echo "[demo-flow] running ${container} -> ${log_name} (session=${session_id})"
  docker exec "$container" bash -lc "openclaw agent --local --agent main --session-id ${session_id} --json --timeout 180 -m $(printf '%q' "$prompt")" | tee "$LOG_DIR/$log_name"
}

run_role_with_reset() {
  local container="$1"
  local prompt="$2"
  local log_name="$3"
  local role_name="$4"
  reset_role_sessions "$container"
  run_role "$container" "$prompt" "$log_name" "$role_name"
}

wait_for_jobs() {
  local failures=0
  for pid in "$@"; do
    if ! wait "$pid"; then
      failures=1
    fi
  done
  if [ "$failures" -ne 0 ]; then
    echo "[demo-flow] one or more worker runs failed" >&2
    exit 1
  fi
}

CHANPIN_PROMPT=$(cat <<'EOF'
你是 chanpin。项目路径是 /workspace/projects/demo-project 。
根据 00_xuqiu/login.md 生成最小交付决策与任务拆解。
要求：
1. 写入 /workspace/projects/demo-project/01_sheji/login-flow.md
2. 写入 /workspace/projects/demo-project/06_jueding/task-001-plan.md
3. task-001-plan.md 必须明确说明：
   - 推荐派发顺序：houduan + qianduan 并行，之后 ceshi
   - houduan 负责最小登录接口示例
   - qianduan 负责最小登录页面示例
   - ceshi 负责验证最小登录前后端交付
4. 不要写任何 JSON 文件
5. 不要修改 tasks/task-001.json
6. 最终只回复一句：CHANPIN-DONE
EOF
)

run_role_with_reset worker-chanpin "$CHANPIN_PROMPT" chanpin.json chanpin

PROJECT_ROOT="$PROJECT_ROOT" ROUTING_FILE="$ROUTING_FILE" python3 - <<'PY'
import json, os, pathlib
project_root = pathlib.Path(os.environ['PROJECT_ROOT'])
routing_file = pathlib.Path(os.environ['ROUTING_FILE'])
plan_text = (project_root / '06_jueding' / 'task-001-plan.md').read_text(encoding='utf-8')

parallel_hint = 'houduan + qianduan 并行' in plan_text or 'houduan 与 qianduan 并行' in plan_text

routing = {
    'dispatch_order': ['houduan', 'qianduan', 'ceshi'],
    'execution_mode': 'parallel-by-deps' if parallel_hint else 'serial-fallback',
    'source': 'host-generated-from-task-001-plan',
    'tasks': [
        {
            'task_id': 'task-001',
            'role': 'houduan',
            'objective': '实现最小登录接口示例',
            'deps': [],
            'input_artifacts': ['00_xuqiu/login.md', '01_sheji/login-flow.md'],
            'output_artifacts': ['02_houduan/login_api.py', '02_houduan/task-001-report.md']
        },
        {
            'task_id': 'task-002',
            'role': 'qianduan',
            'objective': '实现最小登录页面示例',
            'deps': [],
            'input_artifacts': ['00_xuqiu/login.md', '01_sheji/login-flow.md'],
            'output_artifacts': ['03_qianduan/login_page.html', '03_qianduan/task-001-report.md']
        },
        {
            'task_id': 'task-003',
            'role': 'ceshi',
            'objective': '验证最小登录前后端交付',
            'deps': ['task-001', 'task-002'],
            'input_artifacts': ['00_xuqiu/login.md', '02_houduan/login_api.py', '03_qianduan/login_page.html'],
            'output_artifacts': ['04_ceshi/task-001-test-report.md']
        }
    ]
}
routing_file.write_text(json.dumps(routing, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

p = project_root / 'tasks' / 'task-001.json'
data = json.loads(p.read_text(encoding='utf-8'))
data['status'] = 'in_progress'
data['next_step'] = 'route_from_host_manifest_parallel'
data['updated_at'] = '2026-03-10T04:06:00+08:00'
p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
PY

ROUTING_JSON="$(python3 "$ROOT/scripts/read_routing.py")"
echo "$ROUTING_JSON" > "$LOG_DIR/routing.json"

HOUDUAN_PROMPT=$(PROJECT_ROOT="$PROJECT_ROOT" python3 - <<'PY'
import json, os, pathlib
project_root = pathlib.Path(os.environ['PROJECT_ROOT'])
routing = json.loads((project_root / '06_jueding' / 'task-routing.json').read_text())
item = next(x for x in routing['tasks'] if x['role'] == 'houduan')
print(f"""你是 houduan。项目路径是 /workspace/projects/demo-project 。
读取：
- /workspace/projects/demo-project/{item['input_artifacts'][0]}
- /workspace/projects/demo-project/{item['input_artifacts'][1]}
- /workspace/projects/demo-project/tasks/task-001.json

任务单：
- task_id: {item['task_id']}
- objective: {item['objective']}
- deps: {item.get('deps', [])}

要求：
1. 实现 /workspace/projects/demo-project/{item['output_artifacts'][0]}
   - 提供一个最小登录函数或最小 HTTP handler 示例
   - 账号 admin / 密码 123456 时返回 success=true
   - 否则返回 success=false 和错误信息
2. 写入 /workspace/projects/demo-project/{item['output_artifacts'][1]}
   内容包含：改了什么、为什么改、影响范围、如何回滚
3. 最终只回复一句：HOUDUAN-DONE""")
PY
)

QIANDUAN_PROMPT=$(PROJECT_ROOT="$PROJECT_ROOT" python3 - <<'PY'
import json, os, pathlib
project_root = pathlib.Path(os.environ['PROJECT_ROOT'])
routing = json.loads((project_root / '06_jueding' / 'task-routing.json').read_text())
item = next(x for x in routing['tasks'] if x['role'] == 'qianduan')
print(f"""你是 qianduan。项目路径是 /workspace/projects/demo-project 。
读取：
- /workspace/projects/demo-project/{item['input_artifacts'][0]}
- /workspace/projects/demo-project/{item['input_artifacts'][1]}

任务单：
- task_id: {item['task_id']}
- objective: {item['objective']}
- deps: {item.get('deps', [])}

要求：
1. 实现 /workspace/projects/demo-project/{item['output_artifacts'][0]}
   - 包含用户名输入框
   - 包含密码输入框
   - 包含登录按钮
   - 包含调用 /api/login 的最小 fetch 示例
   - 页面风格简洁，暗色背景
2. 写入 /workspace/projects/demo-project/{item['output_artifacts'][1]}
   内容包含：页面变更、交互变化、依赖接口、验收方法
3. 最终只回复一句：QIANDUAN-DONE""")
PY
)

CESHI_PROMPT=$(PROJECT_ROOT="$PROJECT_ROOT" python3 - <<'PY'
import json, os, pathlib
project_root = pathlib.Path(os.environ['PROJECT_ROOT'])
routing = json.loads((project_root / '06_jueding' / 'task-routing.json').read_text())
item = next(x for x in routing['tasks'] if x['role'] == 'ceshi')
print(f"""你是 ceshi。项目路径是 /workspace/projects/demo-project 。
读取并检查：
- /workspace/projects/demo-project/{item['input_artifacts'][0]}
- /workspace/projects/demo-project/{item['input_artifacts'][1]}
- /workspace/projects/demo-project/02_houduan/task-001-report.md
- /workspace/projects/demo-project/{item['input_artifacts'][2]}
- /workspace/projects/demo-project/03_qianduan/task-001-report.md

任务单：
- task_id: {item['task_id']}
- objective: {item['objective']}
- deps: {item.get('deps', [])}

要求：
1. 写入 /workspace/projects/demo-project/{item['output_artifacts'][0]}
2. 测试报告必须包含：版本、范围、步骤、结果、缺陷、复测结论
3. 验收标准：
   - 前端存在登录表单
   - 前端包含 /api/login 调用
   - 后端存在登录接口示例
   - 成功/失败分支都已覆盖说明
4. 若通过，在报告中明确写 PASS
5. 最终只回复一句：CESHI-DONE""")
PY
)

pids=()
run_role_with_reset worker-houduan "$HOUDUAN_PROMPT" houduan.json houduan &
pids+=("$!")
run_role_with_reset worker-qianduan "$QIANDUAN_PROMPT" qianduan.json qianduan &
pids+=("$!")
wait_for_jobs "${pids[@]}"

run_role_with_reset worker-ceshi "$CESHI_PROMPT" ceshi.json ceshi

PROJECT_ROOT="$PROJECT_ROOT" python3 - <<'PY'
import json, os, pathlib
project_root = pathlib.Path(os.environ['PROJECT_ROOT'])
p = project_root / 'STATUS.json'
data = json.loads(p.read_text())
data['status'] = 'ready_for_review'
data['current_stage'] = 'qa_completed_parallel_manifest'
data['updated_at'] = '2026-03-10T04:07:00+08:00'
p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

t = project_root / 'tasks' / 'task-001.json'
task = json.loads(t.read_text())
task['status'] = 'done'
task['next_step'] = 'ready_for_review'
task['updated_at'] = '2026-03-10T04:07:00+08:00'
t.write_text(json.dumps(task, ensure_ascii=False, indent=2) + '\n')
PY

echo "[demo-flow] done"
