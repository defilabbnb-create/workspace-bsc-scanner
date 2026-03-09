# Watchdog Report - Colima Control Center

- generated_at: 2026-03-10 07:07:08
- workflow_state: running

## Active Runs
- task-007A: running | role=qianduan | model=omlx-122b | scope=03_qianduan/index.html#dashboard-alerts
- task-007B: running | role=qianduan | model=omlx-122b | scope=03_qianduan/index.html#containers-logs, 03_qianduan/components.md

## Completed Tasks
- task-006A: done | commit=73c20ccb

## Blocked / Waiting
- task-006B: ready_to_dispatch | next=dispatch_122b
- task-007A: running | next=wait_for_122b_result
- task-007B: running | next=wait_for_122b_result
- task-008A: ready_to_dispatch | next=dispatch_when_frontend_settles
- task-008B: blocked | next=wait_for_dependencies

## Recent Failures
- task-006: timeout | resolution=killed_and_respawned_on_122b

## Ownership Guard
- ownership_map: 06_jueding/ownership_map.md
