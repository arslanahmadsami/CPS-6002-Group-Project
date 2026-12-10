# Member B: coverage and mutation analysis

## Code coverage

Command: `pytest --cov=app --cov-branch --cov-report=term-missing`
(the browser tests are not included, so these numbers come from unit,
integration and reliability-related tests only). Full HTML report:
`reports/coverage/html/index.html` after running the command.

| Module (Member B) | Statements | Branches | Statement + branch coverage |
|---|---|---|---|
| app/equipment.py | 110 | 26 | 100% |
| app/faults.py | 102 | 34 | 100% |
| app/maintenance.py | 102 | 34 | 100% |
| app/reports.py | 72 | 8 | 100% |
| app/validation.py | 22 | 6 | 100% |
| app/errors.py (500 handler added) | 11 | 0 | 100% |
| app/routes.py (`/health/ready` added) | 19 | 0 | 100% |

Whole app: 88% (the rest is in other members' modules: users, auth, status, seed).

100% coverage only shows that every line and branch ran, not that the tests
would notice a mistake. That is why mutation analysis was also used.

## Mutation analysis (mutmut 3.10)

Settings are in `setup.cfg`: the five feature modules are mutated and the
unit and integration tests are run against each mutant.
Commands: `mutmut run`, then `mutmut results` and `mutmut show <id>`.

| Run | Mutants | Killed | Survived | Score |
|---|---|---|---|---|
| 1 (before) | 916 | 833 | 83 | 90.9% |
| 2 (after adding `tests/unit/test_mutation_gaps.py`) | 916 | 901 | 15 | 98.4% |

Survivors in run 1 by module: equipment 17, faults 12, maintenance 23, reports 31.
The full lists of survivors (with the code change) are in
`reports/mutation/run1-survivors.txt` and `run2-survivors.txt`.

### What run 1 found

Most survivors were real gaps in the tests, not harmless changes. The most
important: deleting the title condition from `has_duplicate_open_fault`
survived, so no test checked that a *different* fault on the same equipment
can still be reported (TD-B03 in the defect log). Others: the saved severity,
error message text, wildcard escaping in the name and location columns, sort
orders, completed-in-period boundaries, rounding and CSV labels (TD-B04).

### The 15 survivors left: equivalent mutants

Each was checked by hand; none changes what a user or the database can observe.

| Mutant(s) | Change | Why it is equivalent |
|---|---|---|
| equipment `search_equipment` 33, 35 | no escape character on the asset tag column | asset tags can only contain A-Z, a dash and digits (R1.2), so they never contain `%`, `_` or `\` |
| faults `report_fault` 34, 40 | fault `status=None` or left out | the model's column default is "open" |
| faults `report_fault` 66, 70 | task `status=None` or left out | the model's column default is "scheduled" |
| faults `report_fault` 73 | `[:200]` changed to `[:201]` | "Investigate fault: " + a title of at most 120 characters is never longer than 139 |
| maintenance `overdue_tasks` 2, 4 | no second sort key (id) | SQLite returns rows with equal due dates in id order anyway (would matter on another database) |
| maintenance `validate_task` 97 | looks up `User` even when the id is not a number | `session.get(User, None)` returns None, the same result |
| maintenance `change_task_status` 32 | does not exclude the task itself from "other open tasks" | its status is already "completed" when the query runs, so it is never counted |
| reports `_count_by` 8 | `count(None)` instead of `count(id)` | both count every row |
| reports `build_report` 49, 51, 52 | different default in `.get(severity, 0)` | every severity key is already in the dictionary, so the default is never used |

Mutation score excluding equivalent mutants: 901 / 901 = 100%.
