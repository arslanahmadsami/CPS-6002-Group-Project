# Test cases: audit trail, logging and error pages (shared)

**Version:** v1 (9 December 2026)

Regression and new tests for the fixes of #10 (audit trail, R8.1) and #16 (email in the log, R8.2), plus the request ID log file and error pages (R8, error handling). Expected results come from `docs/requirements.md`. The Result column is filled in when the tests are run.

## A. Audit trail and email masking (R8.1, R8.2)

Unit level for A-01 to A-06 (`mask_email()` in `app/audit.py`, automated in `tests/unit/test_audit_unit.py`); integration level for A-07 to A-16 (`tests/integration/test_audit_logging.py`).

| Test ID | Requirement | Risk | Test | Technique | Expected | Result |
|---|---|---|---|---|---|---|
| TC-A-01 | R8.2 | R-10 | Mask `priya.shah@lab.example` | EP (normal email) | `p***@lab.example` | Pass |
| TC-A-02 | R8.2 | R-10 | Mask `a@lab.example` | BVA (1-character name) | `a***@lab.example` | Pass |
| TC-A-03 | R8.2 | R-10 | Mask a password typed into the email box | Error guessing | `***` (nothing shown) | Pass |
| TC-A-04 | R8.2 | R-10 | Mask an empty email | BVA (empty) | `***` | Pass |
| TC-A-05 | R8.2 | R-10 | Mask `@lab.example` (no name) | EP (invalid) | `***` | Pass |
| TC-A-06 | R8.2 | R-10 | Mask `name@` (no domain) | EP (invalid) | `***` | Pass |
| TC-A-07 | R8.1 | R-11 | Successful login | | Audit event `login` for that user | Pass |
| TC-A-08 | R8.1, R8.2 | R-10, R-11 | Failed login | | Audit event `failed_login` with masked email only | Pass |
| TC-A-09 | R8.2 | R-10 | Password typed into the email box at login | Error guessing | Not in the log; audit details `email=***` | Pass |
| TC-A-10 | R8.2 | R-10 | Successful login | | The email is not in the log | Pass |
| TC-A-11 | R8.1 | R-11 | Booking created | | Audit event `booking_created` with user and asset tag | Pass |
| TC-A-12 | R8.1 | R-11 | Booking cancelled | | Audit event `booking_cancelled` | Pass |
| TC-A-13 | R8.1 | R-11, R-19 | Staff tries to cancel another user's booking | | Audit event `cancel_refused`, logged as a warning | Pass |
| TC-A-14 | R8.1 | R-11 | Admin adds a user | | Audit event `user_created` by the admin | Pass |
| TC-A-15 | R8.1 | R-11, R-23 | Refused (tampered) status change | | Audit event `status_change_refused` | Pass |
| TC-A-16 | R8.1 | R-11 | Logout | | Audit event `logout` | Pass |

TC-K-02 (#16) and TC-K-03 (#10) in `arslan-test-cases.md` are the original known-issue tests; they now pass and are kept as regression tests.

## B. Request IDs and the log file (R8)

Integration level, `tests/integration/test_audit_logging.py`.

| Test ID | Risk | Test | Expected | Result |
|---|---|---|---|---|
| TC-LOG-01 | R-11 | Two requests | Each response has an 8-character `X-Request-ID`, and they differ | Pass |
| TC-LOG-02 | R-10 | Failed login with the log file switched on | The log line contains the request ID and `failed_login`, but not the email | Pass |

## C. Error pages (R8, error handling)

Integration level, `tests/integration/test_audit_logging.py`.

| Test ID | Risk | Test | Expected | Result |
|---|---|---|---|---|
| TC-ERR-01 | | Open a page that does not exist | 404 with "Page not found" | Pass |
| TC-ERR-02 | R-38 | A page raises an unexpected error | 500 with "Something went wrong" and the request ID as reference; no internal details shown; full error in the log | Pass |
