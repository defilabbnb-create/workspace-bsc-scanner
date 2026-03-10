# Watchdog Report - Colima Control Center

- generated_at: 2026-03-10 08:09:25 +0800
- workflow_state: running
- protocol: two-phase-dispatch

## Queue Status
- task-008C: dispatched | role=ceshi | model=omlx-122b | failure=task-008A_failed_in_verification
- task-008B: blocked | role=ceshi | model=omlx-122b

## Active Runs
- task-008C: accepted | role=ceshi | model=omlx-122b | scope=04_ceshi/test-plan.md, 07_shigu/task-008A-ceshi-prep-report.md

## Acceptance Receipts
- task-006A: accepted | accepted_at=2026-03-10T06:52:10+08:00 | eta=12m
- task-007A: accepted | accepted_at=2026-03-10T06:52:14+08:00 | eta=14m
- task-007B: accepted | accepted_at=2026-03-10T06:52:14+08:00 | eta=14m
- task-006B: done | accepted_at=2026-03-10T07:24:00+08:00 | eta=10m
- task-008A: accepted | accepted_at=2026-03-10T07:24:00+08:00 | eta=8m
- task-008C: accepted | accepted_at=2026-03-10T08:05:00+08:00 | eta=Nonem

## Timeout / Protocol Signals
- task-008C: accepted_but_idle (no running signal within 60s)

## Completed Tasks
- task-006A: done | commit=73c20ccb
- task-006B: done | commit=8c572a40
- task-007A: done | commit=b6da89ec
- task-007B: done | commit=b6da89ec

## Blocked / Waiting
- task-008B: blocked | next=wait_for_ready_for_retest
- task-008C: accepted | next=wait_for_running_or_done

## Recent Failures
- task-008A: failed_in_verification | resolution=create_task_008C_and_retest
- task-006B: invalid_completion | resolution=ack_only_completion_on_run_mode
- task-008A: invalid_completion | resolution=ack_only_completion_on_run_mode
- task-006: timeout | resolution=killed_and_respawned_on_122b

## Ownership Guard
- ownership_map: 06_jueding/ownership_map.md
