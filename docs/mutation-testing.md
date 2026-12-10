# Mutation testing and coverage (Arslan)

**Version:** v2 (9 December 2026)
**Author:** Arslan

## 1. Purpose

Coverage shows which lines the tests run. It does not show whether the tests would notice if those lines were wrong. Mutation testing checks that: mutmut makes many small changes to the code (mutants), for example `<` to `<=` or `and` to `or`, and runs the tests against each one. If a test fails, the mutant is **killed**. If all tests still pass, the mutant **survived**, which means a mistake like that could reach users without any test failing.

## 2. Set-up

| Item | Value |
|---|---|
| Tool | mutmut 3.10.0 (settings in `setup.cfg`) |
| Where it runs | GitHub Actions, workflow "Mutation testing" (`.github/workflows/mutation.yml`), Ubuntu, Python 3.12. Runs on pushes to `main` and `Arslan` that change `app/` or `tests/`, and by hand from the Actions tab |
| Report | `tools/mutation_summary.py` writes the score, a table per function and the change made by every surviving mutant; shown on the run's Summary page and saved as the `mutation-report` artifact |
| Score | (killed + timeout) / (total - skipped), the same formula as mutmut's own badge |
| Quality gate | The workflow fails if the score is below **90%**. These functions protect access control, account lockout, redirects and booking integrity, so the bar is high; it is below 100% because equivalent mutants (changes that cannot change behaviour) can never be killed |
| Local run (optional) | `python -m mutmut run`, then `python -m mutmut browse`. Works on Windows but is slower there, because mutmut starts a new Python process for every mutant |

**Scope (Arslan's area):**

| Module | Functions mutated | Requirements |
|---|---|---|
| `app/permissions.py` | `can` | R6.2 |
| `app/status.py` | `is_allowed_transition`, `next_statuses`, `change_status` | R5.2, R5.3 |
| `app/booking.py` | `overlaps`, `find_clash`, `booking_errors`, `parse_date_time` | R2.2 to R2.6 |
| `app/auth.py` | `is_locked`, `register_failed_login`, `is_safe_redirect` | R6.1, R6.6 |
| `app/users.py` | `validate_new_user` | R6.5 |

**How each surviving mutant is handled:**

1. **Equivalent:** the change cannot change behaviour for any input. Recorded with the reason; no test is possible.
2. **Test gap:** a new test is written. Its expected result comes from the requirement or the threat model, not from the mutant, so the test checks the behaviour users need rather than the exact code. The run is repeated to confirm the mutant is now killed.
3. **Accepted:** the code cannot be reached from the app, or the risk is too low to justify a test. The reason is recorded.

## 3. Results

| Run | Tests | Mutants | Killed | Survived | Score | Gate (90%) |
|---|---|---|---|---|---|---|
| Baseline (before new tests) | 180 | 233 | 194 | 39 | 83.3% | Failed |
| After the new tests | 200 | 233 | 229 | 4 | 98.3% | Passed |

Leaving out the 3 equivalent mutants, the tests kill 229 of 230 mutants that can be killed (99.6%). No mutant timed out and none had no tests.

Baseline per function (killed / mutants): `overlaps` 3/3, `parse_date_time` 7/7, `change_status` 11/11, `booking_errors` 41/44, `find_clash` 15/17, `can` 15/18, `is_allowed_transition` 3/5, `next_statuses` 2/4, `is_locked` 2/3, `register_failed_login` 15/17, `validate_new_user` 75/87, `is_safe_redirect` 5/17.

Evidence: `docs/evidence/step16-mutation-baseline.md`, `docs/evidence/step16-mutation-after.md` (the CI reports), screenshots of both runs.

## 4. Analysis of the 39 surviving mutants (baseline)

| # | Function (requirement) | Surviving mutants | What it showed | Category | Action |
|---|---|---|---|---|---|
| 1 | `validate_new_user` (R6.5) | 12: the default `""` for a missing field changed to `None`, removed, or `"XXXX"` | No test sent a form with a field missing, which is possible by editing the form. With `None` the page would crash (500); with `"XXXX"` a missing name would be accepted as "XXXX" | Test gap | TC-U-18: empty form, every field reported and nothing filled in. All 12 killed |
| 2 | `is_safe_redirect` (R6.1, risk R-29) | 12 | Only outside targets were tested (TC-SEC-04, TC-SEC-05). No test checked that a safe `?next=` page is followed, so a mutant that refuses every redirect survived. The backslash check was never tested, and neither was `///`: both are known open-redirect tricks, because browsers read `/\evil.example` and `///evil.example` as `//evil.example` | Test gap (security) | TC-SEC-11 (safe page followed), TC-SEC-12 (`/\`), TC-SEC-13 (`///`), TC-SEC-14 (no leading `/`). 10 killed; 2 equivalent (below) |
| 3 | `is_locked` (R6.6) | 1: `>` changed to `>=` | Boundary gap: tests covered 30 s before the end of the lock (TC-L-05) and 1 s after (TC-L-04), but not the exact end. R6.6 does not say which side the end belongs to; we decided the lock is over at exactly 15 minutes | Test gap (BVA) | TC-L-10 to TC-L-12 (1 s before, on, 1 s after). Killed |
| 4 | `register_failed_login` (R6.6) | 1: count after a lock set to 1 instead of 0 | Nothing checked the count after a lock. With this mutant the account locks again after only 4 failures, which breaks "5 failed logins in a row" | Test gap | TC-L-13. Killed |
| 5 | `register_failed_login` (R8.1) | 1: lock logged at INFO instead of WARNING | Security events are logged as warnings so they stand out (TC-A-13 checks this for a refused cancel); no test checked it for the lock | Test gap (low risk) | TC-L-14. Killed |
| 6 | `find_clash` (R2.4) | 1: clash check across all equipment | No test booked a different item at the same time. With this mutant one booking would block every item in the lab for that hour | Test gap | TC-B-16. Killed |
| 7 | `find_clash` | 1: `continue` changed to `break` | Only runs when `ignore_booking_id` is given, and no page passes it (coverage also shows this line never runs). It is unused code, probably left for a future "edit booking" page | Accepted (dead code) | None. Recommendation: remove the parameter, or test it when editing is added |
| 8 | `booking_errors` (R2.2 to R2.5) | 3: two messages wrapped in `XX`; `or` changed to `and` | The page tests check messages with `in`, so "XX...XX" still contains the expected text (a weak test oracle). No test had only one of the two times missing, e.g. a valid start and an invalid end time; with the `and` mutant that would crash with a 500 error | Test gap | TC-B-17 to TC-B-19 (exact message; each time missing on its own). All 3 killed |
| 9 | `can` (R6.2) | 3: the default for `is_authenticated` removed, set to `True` or set to `None` | Only real users and the logged-out user were tested, never an object without login information, so the "fail closed" default was untested | Test gap (defensive) | TC-R-33. 2 killed; 1 equivalent (below) |
| 10 | `is_allowed_transition` (R5.3) | 2: the default `set()` replaced by `None` | An unknown current status, for example bad data in the database, would crash with a TypeError instead of being refused | Test gap (robustness) | TC-S-23. Both killed |
| 11 | `next_statuses` (R5.2) | 2: no options for any status | Nothing tested the options in the status dropdown, because the status page tests send the form directly. With this mutant the page shows an empty dropdown and nobody can change a status through the page, yet all 180 tests passed. The Cypress scenarios would notice, but they are not part of the mutation run | Test gap | TC-S-24 to TC-S-27 (options for each status, from R5.2). Both killed |

**Equivalent mutants (cannot be killed):**

- `can`: default `False` changed to `None`. Both count as false, so the result is the same for every input.
- `is_safe_redirect`: `and` changed to `or` in the last line, and `urlsplit(target)` changed to `urlsplit(None)`. By the last line the target always starts with exactly one `/`, so `urlsplit` never finds a scheme or a host and the line always returns True; `urlsplit(None)` also gives empty parts. The line is extra protection (defence in depth) that cannot change the result today. We keep it in case the earlier checks are changed later.

## 5. Coverage compared with mutation testing

Branch coverage (`python -m pytest --cov=app --cov-branch --cov-report=term-missing`):

| Module | Before | After | Mutants surviving at baseline |
|---|---|---|---|
| `app/permissions.py` | 100% | 100% | 3 |
| `app/status.py` | 100% | 100% | 4 |
| `app/booking.py` | 98% | 98% | 5 |
| `app/users.py` | 98% | 98% | 12 |
| `app/auth.py` | 88% | 97% | 15 |
| Whole app | 93% | 95% | |

Evidence: `docs/evidence/step16-coverage-before.txt`, `docs/evidence/step16-coverage-after.txt`.

- `permissions.py` and `status.py` had **100% line and branch coverage**, yet 7 mutants survived there. Coverage only shows that code ran, not that the tests checked the result; the empty-dropdown mutant is the clearest case.
- Coverage did point to two of the gaps: the end of `is_safe_redirect` never ran (no test had a safe `?next=`), and the `ignore_booking_id` line in `find_clash` never ran (dead code). Mutation testing found all the others.
- CI now measures branch coverage and fails below 85% (`--cov-fail-under=85` in the Tests job). The gate is a few points below the current figure, so normal changes pass but a change that adds a lot of untested code fails.

## 6. What this says about the tests

- At baseline the tests were strong on the core rules (every mutant in `overlaps`, `parse_date_time` and `change_status` was killed) but had four kinds of gap: only the "refused" side was tested (redirects), the exact boundary point was missing (end of the lock), missing or partial input was never sent (user form, booking times), and some outputs were never read at all (the dropdown options, the log level).
- Two gaps mattered most: a broken status dropdown and an untested open-redirect defence would both have passed every test. This is the "false confidence" a green test suite can give.
- After 20 new tests, every remaining survivor is equivalent or dead code.

## 7. Limitations

- mutmut does not mutate functions with decorators, which includes every page function (`login`, `new_booking`, `update_status` and others). So the lockout check in the login page, the booking lock (`BOOKING_LOCK`) and `permission_required` were not mutated. They are covered by the page tests, the planted-bug check in Step 9, and TC-G-10, which was checked against a hand-made mutant that moves the clash check outside the lock.
- Values outside functions are not mutated: `PERMISSIONS`, `ALLOWED_TRANSITIONS`, `BOOKABLE_STATUSES`, `MAX_FAILED_LOGINS`, `LOCKOUT_MINUTES` and the field length limits. They are tested directly by the decision table (TC-R), state transition (TC-S-01 to TC-S-16) and BVA tests.
- Only Arslan's five modules were mutated; the shared audit and logging code was not.
- A high mutation score does not prove the code is correct. Mutation testing could never have found the double-booking race (issue #22), because single-request tests cannot show it; it needed the concurrency experiment (TC-CON-01).
- A test written to kill a mutant can end up testing the code rather than the requirement. To avoid this, every new test takes its expected result from a requirement (R2.4, R5.2, R5.3, R6.5, R6.6, R8.1) or the threat model (R-29).
