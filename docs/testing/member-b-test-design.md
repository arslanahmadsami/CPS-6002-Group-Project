# Member B: test design

Features covered: equipment inventory and search (R1), fault reporting (R3),
maintenance scheduling and overdue detection (R4) and reporting (R7).
Requirements are in `docs/requirements.md`.

Techniques used:

| Technique | Where | Tests |
|---|---|---|
| Equivalence partitioning (EP) | every form field, search text, task status, user role | `tests/unit/test_equipment_validation.py`, `test_fault_rules.py`, `test_overdue.py`, `test_equipment_search.py` |
| Boundary value analysis (BVA) | field lengths, due date range, report period | same files |
| Date boundaries | overdue rule, report period start/end, on-time completion | `tests/unit/test_overdue.py`, `test_report_totals.py` |
| Decision table | what happens when a fault is reported | `tests/unit/test_fault_rules.py` |
| State transition | fault status, task status, equipment status | `test_fault_rules.py`, `test_overdue.py`, `tests/integration/test_fault_maintenance_workflow.py` |

All date tests use a fixed "today" (`TODAY = 2026-12-08` in `tests/factories.py`)
so they give the same result on any day. Leading and trailing spaces are removed
before lengths are checked, so every length boundary is also tested with spaces around it.

## EP and BVA: form validation

### EQ-1 Asset tag (R1.2): 2 to 5 letters, dash, 3 digits; unique

| Partition | Example values | Expected |
|---|---|---|
| Valid, lower boundary (2 letters) | `AB-123` | accepted |
| Valid, upper boundary (5 letters) | `ABCDE-123` | accepted |
| Valid, lower case / surrounding spaces | `mic-001`, `  MIC-001  ` | accepted, stored as `MIC-001` |
| Invalid: 1 letter / 6 letters | `A-123`, `ABCDEF-123` | "Asset tag must be..." |
| Invalid: 2 / 4 digits | `MIC-01`, `MIC-0001` | refused |
| Invalid: wrong or no separator | `MIC001`, `MIC_001` | refused |
| Invalid: wrong character type | `M1C-001`, `MIC-00A`, `ÄBC-001`, `MIC-001X` | refused |
| Empty / only spaces | `""`, `"   "` | "Asset tag is required." |
| Duplicate (any case) | `mic-001` when `MIC-001` exists | "Another item already uses this asset tag." |
| Edit keeping own tag | same tag, same item | accepted |

### EQ-2 to EQ-5 Name, location, description, status

| Field | Rule | Boundary values tested (length) | Invalid partitions |
|---|---|---|---|
| Name | required, 1..100 | 0, 1, 2, 99, 100, 101; 100 + spaces | only spaces |
| Location | required, 1..100 | 0, 1, 2, 99, 100, 101 | only spaces |
| Description | optional, 0..500 | 0, 1, 500, 501 | |
| Status | one of 4 values, default available | each valid value; missing | `broken`, `AVAILABLE` |

### FR-1 Fault form (R3.2)

| Field | Rule | Boundary values tested | Invalid partitions |
|---|---|---|---|
| Title | 5..120 after trimming | 0, 4, 5, 6, 119, 120, 121; `"  abcd  "` (4) | |
| Description | 10..1000 | 0, 9, 10, 11, 999, 1000, 1001 | |
| Severity | low / medium / high / critical | each valid value | `""`, `urgent`, `HIGH` |
| Equipment | must exist | existing id | `""`, `abc`, `9999`, `-1`, `1.5` |

### MT-3 / MT-4 Maintenance form (R4.2, R4.3)

| Field | Rule | Boundary values tested | Invalid partitions |
|---|---|---|---|
| Due date | today .. today + 365 | today - 365, today - 1, **today**, today + 1, today + 364, **today + 365**, today + 366 | `""`, `tomorrow`, `08/12/2026`, `2026-13-01`, `2026-12-32`, `2027-02-29` |
| Description | 5..200 | 0, 4, 5, 6, 199, 200, 201 | |
| Technician | optional; technician or admin | technician, admin, empty | staff, unknown id, `abc` |

### SR-1 Search (R1.5 to R1.7)

| Partition | Example | Expected |
|---|---|---|
| Empty text | `""` | all items, sorted by asset tag |
| Matches asset tag / name / location / description | `osc-`, `MICROSCOPE`, `chemistry`, `4 channels` | matching items only, case ignored |
| Part of a word | `scope`, `osc` (also in "micr**osc**ope") | all items containing it |
| No match | `nothing like this` | empty list, no error |
| LIKE wildcards and backslash | `%`, `_`, `100%`, `\` | matched literally, in every column |
| Length | 99, 100, 101 characters | 101 is refused |
| Status filter | valid / `broken` | filtered / error, HTTP 400 |
| Combined | text + status + location | AND of all three |

### RP-1 Report period (R7.3)

| Value | Expected |
|---|---|
| empty / missing | default 30 |
| `1`, `2`, `364`, `365`, `" 7 "` | accepted |
| `0`, `366`, `-1`, `abc`, `1.5` | error, default 30 used, HTTP 400 |

## Date boundaries for overdue (R4.5)

| Due date (today = 2026-12-08) | Task status | Overdue? | Days overdue |
|---|---|---|---|
| today - 30 | scheduled | yes | 30 |
| today - 2 | scheduled | yes | 2 |
| **today - 1** | scheduled | **yes** (first overdue day) | 1 |
| **today** | scheduled | **no** | 0 |
| today + 1 | scheduled | no | 0 |
| today - 5 | in_progress | yes | 5 |
| today - 5 | completed / cancelled | no | 0 |
| 2026-11-30 on 2026-12-01 | in_progress | yes | 1 (month boundary) |
| 2026-12-31 on 2027-01-01 | in_progress | yes | 1 (year boundary) |
| 2028-02-28 on 2028-03-01 | in_progress | yes | 2 (leap year) |
| 2027-02-28 on 2027-03-01 | in_progress | yes | 1 (not a leap year) |

Report period and on-time completion boundaries (`test_report_totals.py`,
`test_mutation_gaps.py`): a fault or completion exactly at 00:00:00 on the
first day of the period is included, one second earlier is not; 23:59:59
today is included, 00:00 tomorrow is not. A task completed on its due date
(even at 23:59) is on time; the day after is late.

## Decision table: reporting a fault (R3.3, R3.4)

Conditions: C1 duplicate unresolved fault with the same title on the same equipment;
C2 severity; C3 current equipment status. Actions: A1 accept; A2 equipment status
change; A3 automatic maintenance task (days until due).

| Rule | C1 duplicate | C2 severity | C3 equipment status | A1 accept | A2 new status | A3 task due |
|---|---|---|---|---|---|---|
| DT-1 | yes | any | any | **refuse** | none | none |
| DT-2 | no | low or medium | any | yes | none | none |
| DT-3 | no | high | available or booked | yes | under_maintenance | +2 days |
| DT-4 | no | high | under_maintenance | yes | none | +2 days |
| DT-5 | no | high | out_of_service | yes | none | +2 days |
| DT-6 | no | critical | available or under_maintenance | yes | out_of_service | today |
| DT-7 | no | critical | booked | yes | under_maintenance (R5.2 forbids booked to out_of_service) | today |
| DT-8 | no | critical | out_of_service | yes | none | today |

The table is coded once (`decide_fault_outcome` and `STATUS_CHANGE_ON_FAULT` in
`app/faults.py`). `test_fault_rules.py` tests all 4 x 4 x 2 = 32 combinations of the
conditions (16 new + 16 duplicate), so every rule and every column of the table is covered.
"Duplicate" is further partitioned: open and in-progress faults count; resolved faults,
a different title, or the same title on other equipment do not.

## State transitions

| Machine | Allowed | Tested as refused |
|---|---|---|
| Fault (R3.6) | open→in_progress, open→resolved, in_progress→resolved | open→open, in_progress→open, in_progress→in_progress, resolved→anything, unknown status |
| Task (R4.6) | scheduled→in_progress/completed/cancelled, in_progress→completed/cancelled | same status, backwards, from completed or cancelled, unknown status |
| Equipment (R4.7) | start task: available/booked→under_maintenance; complete last open task: under_maintenance→available | out_of_service stays; another open task on the same item keeps it under maintenance; open tasks on other items or closed tasks on this item do not |

## Traceability: requirement to tests

| Req | Unit (Q1) | Integration / functional (Q2) | E2E (Q2) | Other |
|---|---|---|---|---|
| R1.1 | | `test_inventory_pages.py`, `test_member_b_permissions.py` | journeys 1, 5 | a11y scans |
| R1.2, R1.3 | `test_equipment_validation.py` | `test_inventory_pages.py` | `test_admin_adds_finds_and_deletes_equipment` | |
| R1.4 | | `test_delete_removes_item_and_its_history` | admin journey | |
| R1.5 to R1.7 | `test_equipment_search.py`, `test_mutation_gaps.py` | `test_search_*` | staff journey | Locust search task |
| R3.1, R3.2 | `test_fault_rules.py` (form) | `test_fault_maintenance_workflow.py` | `test_staff_sees_validation_errors_then_fixes_them` | keyboard test |
| R3.3, R3.4 | decision table tests | `test_high_fault_full_workflow`, critical tests, duplicate test | staff and technician journeys | persistence, reliability |
| R3.5 to R3.7 | transition tests | `test_refused_fault_status_change_shows_message`, list filter test | technician journey | |
| R4.1 to R4.4 | `test_overdue.py` (form) | `test_technician_schedules_task_*`, past date test | | |
| R4.5, R4.8 | overdue boundary tests | overdue list and banner tests | `test_technician_sees_and_clears_overdue_maintenance` | |
| R4.6, R4.7 | transition and equipment-status tests | full workflow test | technician journey | |
| R7.1 | | permissions matrix | `test_staff_cannot_reach_maintenance_or_reports` | |
| R7.2 to R7.6 | `test_report_totals.py`, `test_mutation_gaps.py` | `test_report_period_error_and_csv`, seed totals | `test_technician_views_report_and_downloads_csv` | Locust report task |
| R6.2 (pages above) | | `test_member_b_permissions.py` (13 pages x 3 roles + visitor) | | |
