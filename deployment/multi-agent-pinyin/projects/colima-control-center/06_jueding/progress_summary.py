#!/usr/bin/env python3
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path('/Users/v188/workspace-bsc-scanner/deployment/multi-agent-pinyin/projects/colima-control-center')
STATE = ROOT / '06_jueding' / 'task_state.json'
RUNTIME = ROOT / '06_jueding' / 'dispatch_runtime.json'
QUEUE = ROOT / '06_jueding' / 'dispatch_queue.json'
RECEIPTS = ROOT / '06_jueding' / 'acceptance_receipts.json'
EVENTS = ROOT / '06_jueding' / 'task_events.jsonl'
OWNERSHIP = ROOT / '06_jueding' / 'ownership_map.md'
OUT = ROOT / '07_shigu' / 'watchdog_report.md'

TERMINAL_FAILURES = {'invalid_completion', 'dispatch_timeout', 'stalled'}
WAITING_STATUSES = {
    'planned', 'dispatched', 'accepted', 'running', 'blocked',
    'dispatch_timeout', 'accepted_but_idle', 'stalled', 'invalid_completion'
}


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding='utf-8'))


def load_events(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def now_local() -> datetime:
    return datetime.now().astimezone()


def group_latest(events: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for event in events:
        task_id = event.get('task_id')
        if not task_id:
            continue
        prev = latest.get(task_id)
        if prev is None:
            latest[task_id] = event
            continue
        prev_ts = parse_ts(prev.get('ts'))
        cur_ts = parse_ts(event.get('ts'))
        if prev_ts is None or (cur_ts is not None and cur_ts >= prev_ts):
            latest[task_id] = event
    return latest


def main() -> None:
    state = load_json(STATE)
    runtime = load_json(RUNTIME)
    queue = load_json(QUEUE)
    receipts = load_json(RECEIPTS)
    events = load_events(EVENTS)
    latest = group_latest(events)
    now = now_local()
    now_str = now.strftime('%Y-%m-%d %H:%M:%S %z')

    ack_timeout = int(runtime.get('ack_timeout_seconds', 30))
    idle_timeout = int(runtime.get('idle_timeout_seconds', 60))
    stalled_timeout = int(runtime.get('stalled_timeout_seconds', 900))

    lines = [
        '# Watchdog Report - Colima Control Center',
        '',
        f'- generated_at: {now_str}',
        f'- workflow_state: {state.get("workflow", {}).get("state", "unknown")}',
        f'- protocol: {runtime.get("protocol", "unknown")}',
        '',
        '## Queue Status',
    ]

    for item in queue.get('queue', []):
        suffix = f" | failure={item.get('last_failure')}" if item.get('last_failure') else ''
        lines.append(f"- {item.get('task_id')}: {item.get('status')} | role={item.get('role')} | model={item.get('model')}{suffix}")

    lines.extend(['', '## Active Runs'])
    active = runtime.get('active_runs', [])
    lines.extend([
        f"- {item.get('task_id')}: {item.get('status')} | role={item.get('role')} | model={item.get('model')} | scope={', '.join(item.get('owner_scope', []))}"
        for item in active
    ] or ['- none'])

    lines.extend(['', '## Acceptance Receipts'])
    recs = receipts.get('receipts', [])
    lines.extend([
        f"- {item.get('task_id')}: {item.get('status')} | accepted_at={item.get('accepted_at')} | eta={item.get('eta_minutes')}m"
        for item in recs
    ] or ['- none'])

    lines.extend(['', '## Timeout / Protocol Signals'])
    timeout_lines: list[str] = []
    for item in active:
        task_id = item.get('task_id')
        status = item.get('status')
        dispatched_at = parse_ts(item.get('dispatched_at'))
        accepted_at = parse_ts(item.get('accepted_at'))
        running_at = parse_ts(item.get('running_at'))
        ended_at = parse_ts(item.get('ended_at'))
        latest_event = latest.get(task_id, {}) if task_id in latest else {}
        latest_event_ts = parse_ts(latest_event.get('ts'))
        latest_name = latest_event.get('event')
        if ended_at:
            continue
        if latest_name in TERMINAL_FAILURES:
            timeout_lines.append(f'- {task_id}: {latest_name} ({latest_event.get("reason", "protocol violation")})')
            continue
        if dispatched_at and not accepted_at and now - dispatched_at > timedelta(seconds=ack_timeout):
            timeout_lines.append(f'- {task_id}: dispatch_timeout (no ACK within {ack_timeout}s)')
        if accepted_at and not running_at and now - accepted_at > timedelta(seconds=idle_timeout):
            timeout_lines.append(f'- {task_id}: accepted_but_idle (no running signal within {idle_timeout}s)')
        if latest_event_ts and now - latest_event_ts > timedelta(seconds=stalled_timeout):
            timeout_lines.append(f'- {task_id}: stalled (no new event within {stalled_timeout}s)')
    lines.extend(timeout_lines or ['- none'])

    lines.extend(['', '## Completed Tasks'])
    tasks = state.get('tasks', {})
    done = [f"- {k}: {v.get('status')} | commit={v.get('commit') or 'n/a'}" for k, v in tasks.items() if v.get('status') == 'done']
    lines.extend(done or ['- none'])

    lines.extend(['', '## Blocked / Waiting'])
    waiting = [
        f"- {k}: {v.get('status')} | next={v.get('next_step')}"
        for k, v in tasks.items()
        if v.get('status') in WAITING_STATUSES
    ]
    lines.extend(waiting or ['- none'])

    lines.extend(['', '## Recent Failures'])
    failures = runtime.get('recent_failures', [])
    lines.extend([
        f"- {item.get('task_id')}: {item.get('status')} | resolution={item.get('resolution')}"
        for item in failures
    ] or ['- none'])

    lines.extend(['', '## Ownership Guard', f'- ownership_map: {OWNERSHIP.relative_to(ROOT)}'])

    OUT.write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
