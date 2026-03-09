# Watchdog Report - Colima Control Center

- generated_at: 2026-03-10 07:21:13
- workflow_state: running
- protocol: two-phase-dispatch

## Queue Status
- task-006B: planned | role=houduan | model=omlx-122b
- task-008A: planned | role=ceshi | model=omlx-122b
- task-008B: blocked | role=ceshi | model=omlx-122b

## Active Runs
- none

## Acceptance Receipts
- task-006A: accepted | accepted_at=2026-03-10T06:52:10+08:00 | eta=12m
- task-007A: accepted | accepted_at=2026-03-10T06:52:14+08:00 | eta=14m
- task-007B: accepted | accepted_at=2026-03-10T06:52:14+08:00 | eta=14m

## Timeout Signals
- none

## Completed Tasks
- task-006A: done | commit=73c20ccb
- task-007A: done | commit=b6da89ec
- task-007B: done | commit=b6da89ec

## Blocked / Waiting
- task-006B: planned | next=dispatch_and_require_ack
- task-008A: planned | next=dispatch_and_require_ack
- task-008B: blocked | next=wait_for_verified_dependencies

## Recent Failures
- task-006: timeout | resolution=killed_and_respawned_on_122b

## Ownership Guard
- ownership_map: 06_jueding/ownership_map.md
