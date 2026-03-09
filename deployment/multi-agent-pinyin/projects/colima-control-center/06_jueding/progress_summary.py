#!/usr/bin/env python3
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

ROOT = Path('/Users/v188/workspace-bsc-scanner/deployment/multi-agent-pinyin/projects/colima-control-center')
STATE = ROOT / '06_jueding' / 'task_state.json'
RUNTIME = ROOT / '06_jueding' / 'dispatch_runtime.json'
OWNERSHIP = ROOT / '06_jueding' / 'ownership_map.md'
OUT = ROOT / '07_shigu' / 'watchdog_report.md'


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding='utf-8'))


def main() -> None:
    state = load_json(STATE)
    runtime = load_json(RUNTIME)
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    lines = [
        '# Watchdog Report - Colima Control Center',
        '',
        f'- generated_at: {now}',
        f'- workflow_state: {state.get("workflow", {}).get("state", "unknown")}',
        '',
        '## Active Runs',
    ]

    active = runtime.get('active_runs', [])
    if active:
        for item in active:
            lines.extend([
                f"- {item.get('task_id')}: {item.get('status')} | role={item.get('role')} | model={item.get('model')} | scope={', '.join(item.get('owner_scope', []))}",
            ])
    else:
        lines.append('- none')

    lines.extend(['', '## Completed Tasks'])
    tasks = state.get('tasks', {})
    done = [f"- {k}: {v.get('status')} | commit={v.get('commit') or 'n/a'}" for k, v in tasks.items() if v.get('status') == 'done']
    lines.extend(done or ['- none'])

    lines.extend(['', '## Blocked / Waiting'])
    blocked = [f"- {k}: {v.get('status')} | next={v.get('next_step')}" for k, v in tasks.items() if v.get('status') in {'blocked', 'ready_to_dispatch', 'running'}]
    lines.extend(blocked or ['- none'])

    lines.extend(['', '## Recent Failures'])
    failures = runtime.get('recent_failures', [])
    if failures:
        for item in failures:
            lines.append(f"- {item.get('task_id')}: {item.get('status')} | resolution={item.get('resolution')}")
    else:
        lines.append('- none')

    lines.extend(['', '## Ownership Guard', f'- ownership_map: {OWNERSHIP.relative_to(ROOT)}'])

    OUT.write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
