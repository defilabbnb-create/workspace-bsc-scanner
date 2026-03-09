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
roles = routing.get('dispatch_order') or []
if not roles:
    print('[route] dispatch_order empty', file=sys.stderr)
    sys.exit(1)

mapping = {}
for item in routing.get('tasks', []):
    role = item.get('role')
    if role:
        mapping[role] = item

print(json.dumps({
    'dispatch_order': roles,
    'source': routing.get('source', 'unknown'),
    'tasks': mapping,
}, ensure_ascii=False, indent=2))
