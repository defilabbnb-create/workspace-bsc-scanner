#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path('/Users/v188/workspace-bsc-scanner/deployment/multi-agent-pinyin/projects/colima-control-center')
DECISION = ROOT / '06_jueding'
STATE = DECISION / 'task_state.json'
RUNTIME = DECISION / 'dispatch_runtime.json'
QUEUE = DECISION / 'dispatch_queue.json'
RECEIPTS = DECISION / 'acceptance_receipts.json'
EVENTS = DECISION / 'task_events.jsonl'
OWNERSHIP = DECISION / 'ownership_map.md'
OUT = ROOT / '07_shigu' / 'watchdog_report.md'
SHIGU = ROOT / '07_shigu'
CESHI = ROOT / '04_ceshi'

TERMINAL_FAILURES = {
    'invalid_completion',
    'dispatch_timeout',
    'stalled',
    'failed_in_verification',
    'protocol_write_failure',
    'tool_validation_failure',
}
WAITING_STATUSES = {
    'planned', 'dispatched', 'accepted', 'running', 'blocked',
    'dispatch_timeout', 'accepted_but_idle', 'stalled', 'invalid_completion',
    'ready_for_retest', 'needs_redispatch'
}
CONTROL_PLANE_FAILURES = {
    'reconcile_missed',
    'gate_evaluation_failed',
    'stale_state_detected',
    'control_plane_write_failure',
    'autopilot_dispatch_failure',
}


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding='utf-8'))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def load_events(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        event['_dt'] = parse_ts(event.get('ts'))
        events.append(event)
    return events


def save_events(path: Path, events: list[dict[str, Any]]) -> None:
    lines: list[str] = []
    for event in events:
        payload = {k: v for k, v in event.items() if not k.startswith('_')}
        lines.append(json.dumps(payload, ensure_ascii=False))
    path.write_text('\n'.join(lines) + ('\n' if lines else ''), encoding='utf-8')


def parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        m = re.match(r'^(.*[+-]\d{2})(\d{2})$', value)
        if m and ':' not in value[-6:]:
            value = f'{m.group(1)}:{m.group(2)}'
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def fmt_ts(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.astimezone().isoformat(timespec='seconds')


def now_local() -> datetime:
    return datetime.now().astimezone()


def sort_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(events, key=lambda e: (e.get('_dt') or datetime.min.replace(tzinfo=timezone.utc), e.get('task_id', ''), e.get('event', '')))


def group_events(events: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for event in sort_events(events):
        task_id = event.get('task_id')
        if not task_id:
            continue
        grouped.setdefault(task_id, []).append(event)
    return grouped


def latest_event(events: list[dict[str, Any]], names: set[str] | None = None) -> dict[str, Any] | None:
    for event in reversed(events):
        if names is None or event.get('event') in names:
            return event
    return None


def find_report_files(task_id: str) -> list[Path]:
    candidates = list(SHIGU.glob(f'{task_id}*.md')) + list(CESHI.glob(f'{task_id}*.md'))
    if task_id == 'task-008B':
        for extra in [SHIGU / 'task-008B-ceshi-report.md', CESHI / 'test-report.md']:
            if extra.exists() and extra not in candidates:
                candidates.append(extra)
    return [path for path in candidates if path.exists()]


def extract_commit(text: str) -> str | None:
    patterns = [
        r'commit_hash:\s*([0-9a-f]{7,40})',
        r'commit:\s*([0-9a-f]{7,40})',
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(1)
    return None


def report_indicates_pass(text: str) -> bool:
    needles = [
        'pass_or_fail: pass',
        '可进入 verified: true',
        'validation_result: all pass',
        'validation_result: pass',
    ]
    lower = text.lower()
    return any(n.lower() in lower for n in needles)


def report_has_blocker(text: str) -> bool:
    lower = text.lower()
    return 'blocker: true' in lower or 'release blocking: true' in lower


def evaluate_verified_gate(task_id: str, task_events: list[dict[str, Any]], task: dict[str, Any], receipts: dict[str, Any], runtime: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    completion = latest_event(task_events, {'task_complete'})
    if not completion or completion.get('status') != 'pass':
        return False, {'reason': 'missing_pass_completion'}

    report_texts: list[str] = []
    report_files = find_report_files(task_id)
    for path in report_files:
        report_texts.append(path.read_text(encoding='utf-8'))
    merged = '\n'.join(report_texts)

    receipt = next((x for x in receipts.get('receipts', []) if x.get('task_id') == task_id), {})
    completed_run = next((x for x in runtime.get('completed_runs', []) if x.get('task_id') == task_id), {})
    active_run = next((x for x in runtime.get('active_runs', []) if x.get('task_id') == task_id), {})

    commit = (
        extract_commit(merged)
        or task.get('commit')
        or receipt.get('commit')
        or completed_run.get('commit')
        or active_run.get('commit')
    )

    has_validation = 'validation_result:' in merged.lower() or 'validation_commands:' in merged.lower()
    pass_ok = report_indicates_pass(merged)
    blocker = report_has_blocker(merged)

    gate_ok = bool(commit and has_validation and pass_ok and not blocker)
    return gate_ok, {
        'commit': commit,
        'report_files': [str(p.relative_to(ROOT)) for p in report_files],
        'has_validation': has_validation,
        'pass_ok': pass_ok,
        'blocker': blocker,
        'reason': None if gate_ok else 'delivery_package_incomplete_or_blocked',
    }


def ensure_receipt(receipts: dict[str, Any], task_id: str) -> dict[str, Any]:
    for item in receipts.setdefault('receipts', []):
        if item.get('task_id') == task_id:
            return item
    item: dict[str, Any] = {'task_id': task_id}
    receipts['receipts'].append(item)
    return item


def reconcile() -> dict[str, Any]:
    state = load_json(STATE)
    runtime = load_json(RUNTIME)
    queue = load_json(QUEUE)
    receipts = load_json(RECEIPTS)
    events = load_events(EVENTS)
    grouped = group_events(events)
    now = now_local()

    changed = False
    actions: list[str] = []

    for task_id, task_events in grouped.items():
        tasks = state.setdefault('tasks', {})
        task = tasks.setdefault(task_id, {})
        completion = latest_event(task_events, {'task_complete'})
        if completion and completion.get('status') == 'pass':
            gate_ok, gate = evaluate_verified_gate(task_id, task_events, task, receipts, runtime)
            if not gate_ok:
                if latest_event(task_events, {'gate_evaluation_failed'}) is None:
                    events.append({
                        'ts': fmt_ts(now),
                        'task_id': task_id,
                        'event': 'gate_evaluation_failed',
                        'reason': gate.get('reason'),
                    })
                    actions.append(f'{task_id}: gate_evaluation_failed')
                    changed = True
                continue

            if task.get('status') != 'verified':
                task['status'] = 'verified'
                task['commit'] = gate.get('commit')
                task['next_step'] = 'project_review'
                changed = True
                actions.append(f'{task_id}: task_state->verified')

            qitems = queue.get('queue', [])
            new_queue = [item for item in qitems if item.get('task_id') != task_id]
            if len(new_queue) != len(qitems):
                queue['queue'] = new_queue
                changed = True
                actions.append(f'{task_id}: removed_from_queue')

            active = runtime.get('active_runs', [])
            moved_run: dict[str, Any] | None = None
            kept_active: list[dict[str, Any]] = []
            for item in active:
                if item.get('task_id') == task_id:
                    moved_run = dict(item)
                else:
                    kept_active.append(item)
            if moved_run is not None:
                runtime['active_runs'] = kept_active
                moved_run['status'] = 'verified'
                moved_run['ended_at'] = completion.get('ts') or fmt_ts(now)
                moved_run['commit'] = gate.get('commit')
                completed = runtime.setdefault('completed_runs', [])
                replaced = False
                for idx, item in enumerate(completed):
                    if item.get('task_id') == task_id and item.get('run_id') == moved_run.get('run_id'):
                        completed[idx] = moved_run
                        replaced = True
                        break
                if not replaced:
                    completed.append(moved_run)
                changed = True
                actions.append(f'{task_id}: active_run->completed_run')
            else:
                for item in runtime.setdefault('completed_runs', []):
                    if item.get('task_id') == task_id:
                        item['status'] = 'verified'
                        item['commit'] = gate.get('commit')

            receipt = ensure_receipt(receipts, task_id)
            if receipt.get('status') != 'verified' or receipt.get('commit') != gate.get('commit'):
                accepted = latest_event(task_events, {'accepted', 'task_ack'})
                receipt['status'] = 'verified'
                receipt['commit'] = gate.get('commit')
                receipt['verified_at'] = completion.get('ts') or fmt_ts(now)
                if accepted and accepted.get('ts'):
                    receipt['accepted_at'] = fmt_ts(accepted.get('_dt')) or accepted.get('ts')
                changed = True
                actions.append(f'{task_id}: receipt->verified')

            if latest_event(task_events, {'state_reconciled'}) is None:
                events.append({
                    'ts': completion.get('ts') or fmt_ts(now),
                    'task_id': task_id,
                    'event': 'state_reconciled',
                    'to': 'verified',
                    'by': 'chanpin_autopilot',
                    'commit': gate.get('commit'),
                })
                changed = True
                actions.append(f'{task_id}: state_reconciled_event')

    if changed:
        ts = fmt_ts(now)
        state['updated_at'] = ts
        queue['updated_at'] = ts
        runtime['updated_at'] = ts
        receipts['updated_at'] = ts
        save_json(STATE, state)
        save_json(QUEUE, queue)
        save_json(RUNTIME, runtime)
        save_json(RECEIPTS, receipts)
        save_events(EVENTS, sort_events(events))

    return {'changed': changed, 'actions': actions}


def summarize() -> str:
    state = load_json(STATE)
    runtime = load_json(RUNTIME)
    queue = load_json(QUEUE)
    receipts = load_json(RECEIPTS)
    events = load_events(EVENTS)
    grouped = group_events(events)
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

    qitems = queue.get('queue', [])
    lines.extend([
        f"- {item.get('task_id')}: {item.get('status')} | role={item.get('role')} | model={item.get('model')}"
        for item in qitems
    ] or ['- none'])

    lines.extend(['', '## Active Runs'])
    active = runtime.get('active_runs', [])
    lines.extend([
        f"- {item.get('task_id')}: {item.get('status')} | role={item.get('role')} | model={item.get('model')} | scope={', '.join(item.get('owner_scope', []))}"
        for item in active
    ] or ['- none'])

    lines.extend(['', '## Acceptance Receipts'])
    lines.extend([
        f"- {item.get('task_id')}: {item.get('status')} | accepted_at={item.get('accepted_at')} | verified_at={item.get('verified_at', 'n/a')}"
        for item in receipts.get('receipts', [])
    ] or ['- none'])

    lines.extend(['', '## Timeout / Protocol Signals'])
    timeout_lines: list[str] = []
    latest_by_task = {task_id: items[-1] for task_id, items in grouped.items() if items}
    for item in active:
        task_id = item.get('task_id')
        dispatched_at = parse_ts(item.get('dispatched_at'))
        accepted_at = parse_ts(item.get('accepted_at'))
        running_at = parse_ts(item.get('running_at'))
        latest_item = latest_by_task.get(task_id, {})
        latest_ts = latest_item.get('_dt')
        latest_name = latest_item.get('event')
        if latest_name in TERMINAL_FAILURES | CONTROL_PLANE_FAILURES:
            timeout_lines.append(f"- {task_id}: {latest_name} ({latest_item.get('reason', 'protocol/control-plane issue')})")
            continue
        if dispatched_at and not accepted_at and now - dispatched_at > timedelta(seconds=ack_timeout):
            timeout_lines.append(f'- {task_id}: dispatch_timeout (no ACK within {ack_timeout}s)')
        if accepted_at and not running_at and now - accepted_at > timedelta(seconds=idle_timeout):
            timeout_lines.append(f'- {task_id}: accepted_but_idle (no running signal within {idle_timeout}s)')
        if latest_ts and now - latest_ts > timedelta(seconds=stalled_timeout):
            timeout_lines.append(f'- {task_id}: stalled (no new event within {stalled_timeout}s)')
    lines.extend(timeout_lines or ['- none'])

    lines.extend(['', '## Control Plane Alerts'])
    cp_alerts: list[str] = []
    for task_id, items in grouped.items():
        completion = latest_event(items, {'task_complete'})
        if completion and completion.get('status') == 'pass':
            task = state.get('tasks', {}).get(task_id, {})
            if task.get('status') != 'verified':
                cp_alerts.append(f'- {task_id}: stale_state_detected | event says pass but task_state={task.get("status")}')
    lines.extend(cp_alerts or ['- none'])

    lines.extend(['', '## Completed Tasks'])
    done = [
        f"- {k}: {v.get('status')} | commit={v.get('commit') or 'n/a'}"
        for k, v in state.get('tasks', {}).items()
        if v.get('status') in {'done', 'verified'}
    ]
    lines.extend(done or ['- none'])

    lines.extend(['', '## Blocked / Waiting'])
    waiting = [
        f"- {k}: {v.get('status')} | next={v.get('next_step')}"
        for k, v in state.get('tasks', {}).items()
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
    return '\n'.join(lines) + '\n'


def main() -> None:
    parser = argparse.ArgumentParser(description='Colima Control Center progress summary / reconcile')
    parser.add_argument('--summary', action='store_true', help='Only regenerate watchdog report')
    parser.add_argument('--reconcile', action='store_true', help='Reconcile control-plane state from task_events.jsonl before regenerating report')
    args = parser.parse_args()

    if args.reconcile:
        result = reconcile()
        print(json.dumps(result, ensure_ascii=False))

    report = summarize()
    OUT.write_text(report, encoding='utf-8')
    if not args.reconcile:
        print(json.dumps({'changed': False, 'report': str(OUT.relative_to(ROOT))}, ensure_ascii=False))


if __name__ == '__main__':
    main()
