# Watchdog Report - Colima Control Center

- generated_at: 2026-03-10 09:03:35 +0800
- workflow_state: running
- protocol: two-phase-dispatch

## Queue Status
- task-008B: dispatched | role=ceshi | model=omlx-122b
- task-006C: dispatched | role=houduan | model=omlx-122b | failure=defect-008B-001

## Active Runs
- task-006C: dispatched | role=houduan | model=omlx-122b | scope=

## Acceptance Receipts
- task-006A: accepted | accepted_at=2026-03-10T06:52:10+08:00 | eta=12m
- task-007A: accepted | accepted_at=2026-03-10T06:52:14+08:00 | eta=14m
- task-007B: accepted | accepted_at=2026-03-10T06:52:14+08:00 | eta=14m
- task-006B: done | accepted_at=2026-03-10T07:24:00+08:00 | eta=10m
- task-008A: failed_in_verification | accepted_at=2026-03-10T07:24:00+08:00 | eta=8m
- task-008C: done | accepted_at=2026-03-10T08:17:00+08:00 | eta=8m
- task-008B: failed_in_verification | accepted_at=2026-03-10T08:32:00+08:00 | eta=Nonem

## Timeout / Protocol Signals
- task-006C: dispatch_timeout (no ACK within 30s)

## Completed Tasks
- task-006A: done | commit=73c20ccb
- task-006B: done | commit=8c572a40
- task-007A: done | commit=b6da89ec
- task-007B: done | commit=b6da89ec
- task-008C: done | commit=17b0e2b9818d356bd379f8f42b9f2c7ff22e018a

## Blocked / Waiting
- task-006C: dispatched | next=wait_for_ack_then_fix_system_probe

## Recent Failures
- task-008B: failed_in_verification | resolution=business_logic_failure_detected_plus_protocol_tooling_failure_on_defect_write
- task-008C: tool_validation_failure | resolution=worker_passed_object_to_write_content
- task-008A: failed_in_verification | resolution=create_task_008C_and_retest
- task-006B: invalid_completion | resolution=ack_only_completion_on_run_mode

## Ownership Guard
- ownership_map: 06_jueding/ownership_map.md
