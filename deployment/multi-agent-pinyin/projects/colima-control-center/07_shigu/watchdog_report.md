# Watchdog Report - Colima Control Center

- generated_at: 2026-03-10 07:51:10 +0800
- workflow_state: running
- protocol: two-phase-dispatch

## Queue Status
- task-006B: dispatched | role=houduan | model=omlx-122b
- task-008A: dispatched | role=ceshi | model=omlx-122b
- task-008B: blocked | role=ceshi | model=omlx-122b

## Active Runs
- task-006B: dispatched | role=houduan | model=omlx-122b | scope=02_houduan/control_api.py
- task-008A: dispatched | role=ceshi | model=omlx-122b | scope=04_ceshi/test-plan.md, 07_shigu/task-008A-ceshi-prep-report.md

## Acceptance Receipts
- task-006A: accepted | accepted_at=2026-03-10T06:52:10+08:00 | eta=12m
- task-007A: accepted | accepted_at=2026-03-10T06:52:14+08:00 | eta=14m
- task-007B: accepted | accepted_at=2026-03-10T06:52:14+08:00 | eta=14m
- task-006B: done | accepted_at=2026-03-10T07:24:00+08:00 | eta=10m
- task-008A: accepted | accepted_at=2026-03-10T07:24:00+08:00 | eta=8m

## Timeout / Protocol Signals
- task-006B: dispatch_timeout (no ACK within 30s)
- task-008A: dispatch_timeout (no ACK within 30s)
- task-008A: stalled (no new event within 900s)

## Completed Tasks
- task-006A: done | commit=73c20ccb
- task-006B: done | commit=8c572a40
- task-007A: done | commit=b6da89ec
- task-007B: done | commit=b6da89ec

## Blocked / Waiting
- task-008A: dispatched | next=wait_for_file_ack_or_done
- task-008B: blocked | next=wait_for_verified_dependencies

## Recent Failures
- task-006B: invalid_completion | resolution=ack_only_completion_on_run_mode
- task-008A: invalid_completion | resolution=ack_only_completion_on_run_mode
- task-006: timeout | resolution=killed_and_respawned_on_122b

## Ownership Guard
- ownership_map: 06_jueding/ownership_map.md
