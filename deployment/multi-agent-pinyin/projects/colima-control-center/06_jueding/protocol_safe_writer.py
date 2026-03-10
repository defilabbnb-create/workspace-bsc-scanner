#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path('/Users/v188/workspace-bsc-scanner/deployment/multi-agent-pinyin/projects/colima-control-center/06_jueding')


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding='utf-8'))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def append_event(event: dict[str, Any]) -> None:
    event_path = ROOT / 'task_events.jsonl'
    with event_path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(event, ensure_ascii=False) + '\n')


def cmd_task_ack(payload: dict[str, Any]) -> None:
    task_id = payload['task_id']
    ts = payload['ts']
    session_key = payload['session_key']
    status = payload.get('status', 'accepted')
    phase = payload.get('phase', 'worker')
    details = payload.get('details', '')

    state_path = ROOT / 'task_state.json'
    state = load_json(state_path)
    task = state.setdefault('tasks', {}).setdefault(task_id, {})
    task['status'] = 'accepted'
    task['session_key'] = session_key
    task['next_step'] = 'wait_for_running_or_done'
    state['updated_at'] = ts
    save_json(state_path, state)

    runtime_path = ROOT / 'dispatch_runtime.json'
    runtime = load_json(runtime_path)
    for item in runtime.get('active_runs', []):
        if item.get('task_id') == task_id:
            item['status'] = 'accepted'
            item['accepted_at'] = ts
    runtime['updated_at'] = ts
    save_json(runtime_path, runtime)

    receipts_path = ROOT / 'acceptance_receipts.json'
    receipts = load_json(receipts_path)
    items = receipts.setdefault('receipts', [])
    items = [x for x in items if x.get('task_id') != task_id]
    items.append({
        'task_id': task_id,
        'status': status,
        'session_key': session_key,
        'accepted_at': ts,
        'phase': phase,
        'details': details,
    })
    receipts['receipts'] = items
    receipts['updated_at'] = ts
    save_json(receipts_path, receipts)

    append_event({
        'event': 'task_ack',
        'ts': ts,
        'task_id': task_id,
        'session_key': session_key,
        'status': status,
        'phase': phase,
        'details': details,
    })


def cmd_task_fail(payload: dict[str, Any]) -> None:
    task_id = payload['task_id']
    ts = payload['ts']
    reason = payload['reason']
    status = payload.get('status', 'protocol_write_failure')

    state_path = ROOT / 'task_state.json'
    state = load_json(state_path)
    task = state.setdefault('tasks', {}).setdefault(task_id, {})
    task['status'] = status
    task['next_step'] = payload.get('next_step', 'redispatch_with_safe_writer')
    state['updated_at'] = ts
    save_json(state_path, state)

    runtime_path = ROOT / 'dispatch_runtime.json'
    runtime = load_json(runtime_path)
    active = []
    for item in runtime.get('active_runs', []):
        if item.get('task_id') == task_id:
            item['status'] = status
            item['ended_at'] = ts
            runtime.setdefault('recent_failures', []).insert(0, {
                'task_id': task_id,
                'label': item.get('label'),
                'role': item.get('role'),
                'model': item.get('model'),
                'status': status,
                'resolution': reason,
            })
        else:
            active.append(item)
    runtime['active_runs'] = active
    runtime['updated_at'] = ts
    save_json(runtime_path, runtime)

    append_event({
        'event': status,
        'ts': ts,
        'task_id': task_id,
        'reason': reason,
    })


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit('usage: protocol_safe_writer.py <json-payload>')
    payload = json.loads(sys.argv[1])
    command = payload['command']
    if command == 'task_ack':
        cmd_task_ack(payload)
        return
    if command == 'task_fail':
        cmd_task_fail(payload)
        return
    raise SystemExit(f'unknown command: {command}')


if __name__ == '__main__':
    main()
