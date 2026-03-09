#!/usr/bin/env python3
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT / 'projects' / 'demo-project'
ROUTING = PROJECT_ROOT / '06_jueding' / 'task-routing.json'

if not ROUTING.exists():
    print(f'[route] missing routing file: {ROUTING}', file=sys.stderr)
    sys.exit(1)

routing = json.loads(ROUTING.read_text(encoding='utf-8'))
tasks = routing.get('tasks') or []
if not tasks:
    print('[route] tasks empty', file=sys.stderr)
    sys.exit(1)

mapping = {}
for item in tasks:
    role = item.get('role')
    if role:
        mapping.setdefault(role, []).append(item)

parallel_groups = []
remaining = [dict(item) for item in tasks]
completed = set()

while remaining:
    ready = [item for item in remaining if all(dep in completed for dep in item.get('deps', []))]
    if not ready:
        print('[route] dependency cycle or unresolved deps', file=sys.stderr)
        sys.exit(1)
    parallel_groups.append([
        {
            'task_id': item.get('task_id'),
            'role': item.get('role'),
            'deps': item.get('deps', []),
            'objective': item.get('objective'),
        }
        for item in ready
    ])
    for item in ready:
        completed.add(item.get('task_id'))
        remaining.remove(item)

print(json.dumps({
    'dispatch_order': routing.get('dispatch_order', []),
    'execution_mode': routing.get('execution_mode', 'unknown'),
    'source': routing.get('source', 'unknown'),
    'parallel_groups': parallel_groups,
    'tasks_by_role': mapping,
}, ensure_ascii=False, indent=2))
