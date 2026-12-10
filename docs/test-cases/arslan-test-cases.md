# Test cases: roles, booking and status

## Techniques used and why

| Technique | Used for | Why |
|---|---|---|
| Decision table | Role permissions (R6.2) | Many role and action combinations; each combination is one rule to test |
| Equivalence partitioning (EP) | Add user form (R6.5); which equipment can be booked (R2.5) | Inputs fall into groups that should behave the same; one test per group |
| Boundary value analysis (BVA) | Field lengths (R6.5, R2.7); booking times (R2.2 to R2.4) | Defects cluster at limits, so each limit is tested just below, on and just above |
| State transition | Equipment status (R5.2, R5.3) | Status is a state machine; every allowed and every refused change is tested |
| Security / error guessing | IDOR, CSRF, open redirect, tampering, information disclosure | Threats from the STRIDE threat model |

## A. Decision table: role permissions (R6.2)

Unit level: `can(user, action)` in `app/permissions.py`. Automated test: `tests/unit/test_permissions_unit.py`.

| Test ID | Risk | Role | Action | Expected | Result |
|---|---|---|---|---|---|
| TC-R-01 | R-01 | admin | view_equipment | Allowed | Pass |
| TC-R-02 | R-01 | admin | manage_equipment | Allowed | Pass |
| TC-R-03 | R-01 | admin | change_status | Allowed | Pass |
| TC-R-04 | R-01 | admin | book_equipment | Allowed | Pass |
| TC-R-05 | R-01 | admin | cancel_own_booking | Allowed | Pass |
| TC-R-06 | R-01 | admin | cancel_any_booking | Allowed | Pass |
| TC-R-07 | R-01 | admin | report_fault | Allowed | Pass |
| TC-R-08 | R-01 | admin | manage_maintenance | Allowed | Pass |
| TC-R-09 | R-01 | admin | view_reports | Allowed | Pass |
| TC-R-10 | R-01 | admin | manage_users | Allowed | Pass |
| TC-R-11 | R-01 | technician | view_equipment | Allowed | Pass |
| TC-R-12 | R-01 | technician | manage_equipment | Refused | Pass |
| TC-R-13 | R-01 | technician | change_status | Allowed | Pass |
| TC-R-14 | R-01 | technician | book_equipment | Allowed | Pass |
| TC-R-15 | R-01 | technician | cancel_own_booking | Allowed | Pass |
| TC-R-16 | R-01 | technician | cancel_any_booking | Refused | Pass |
| TC-R-17 | R-01 | technician | report_fault | Allowed | Pass |
| TC-R-18 | R-01 | technician | manage_maintenance | Allowed | Pass |
| TC-R-19 | R-01 | technician | view_reports | Allowed | Pass |
| TC-R-20 | R-01 | technician | manage_users | Refused | Pass |
| TC-R-21 | R-01 | staff | view_equipment | Allowed | Pass |
| TC-R-22 | R-01 | staff | manage_equipment | Refused | Pass |
| TC-R-23 | R-01 | staff | change_status | Refused | Pass |
| TC-R-24 | R-01 | staff | book_equipment | Allowed | Pass |
| TC-R-25 | R-01 | staff | cancel_own_booking | Allowed | Pass |
| TC-R-26 | R-01 | staff | cancel_any_booking | Refused | Pass |
| TC-R-27 | R-01 | staff | report_fault | Allowed | Pass |
| TC-R-28 | R-01 | staff | manage_maintenance | Refused | Pass |
| TC-R-29 | R-01 | staff | view_reports | Refused | Pass |
| TC-R-30 | R-01 | staff | manage_users | Refused | Pass |
| TC-R-31 | R-02 | not logged in | every action | Refused | Pass |
| TC-R-32 | R-01 | admin | an unknown action name | Refused (fail closed) | Pass |
| TC-R-33 | R-01 | Something that is not a user (no login information) | view_equipment | Refused (fail closed) | Pass |

## B. EP and BVA: Add user form (R6.5)

Unit level: `validate_new_user()` in `app/users.py`. Boundaries: name 1 to 100 characters; email at most 120 characters; password at least 8 characters. Automated test: `tests/unit/test_user_validation_unit.py`.

| Test ID | Risk | Field | Test data | Technique | Expected | Result |
|---|---|---|---|---|---|---|
| TC-U-01 | R-08 | Name | Empty | BVA (0) | Refused: "Name is required." | Pass |
| TC-U-02 | R-08 | Name | Spaces only | EP (blank) | Refused: "Name is required." | Pass |
| TC-U-03 | R-08 | Name | 1 character | BVA (min) | Accepted | Pass |
| TC-U-04 | R-08 | Name | 100 characters | BVA (max) | Accepted | Pass |
| TC-U-05 | R-08 | Name | 101 characters | BVA (max + 1) | Refused: "Name must be at most 100 characters." | Pass |
| TC-U-06 | R-06, R-08 | Password | 7 characters | BVA (min - 1) | Refused: "Password must be at least 8 characters." | Pass |
| TC-U-07 | R-06, R-08 | Password | 8 characters | BVA (min) | Accepted | Pass |
| TC-U-08 | R-08 | Email | `not-an-email` | EP (invalid format) | Refused: "Enter a valid email address." | Pass |
| TC-U-09 | R-08 | Email | `new.user@test.example` | EP (valid) | Accepted | Pass |
| TC-U-10 | R-08 | Email | An email that already exists | EP (duplicate) | Refused: "A user with this email already exists." | Pass |
| TC-U-11 | R-08 | Email | An existing email in different capitals | EP (duplicate) | Refused: "A user with this email already exists." | Pass |
| TC-U-12 | R-08 | Email | Valid email, 120 characters | BVA (max) | Accepted | Pass |
| TC-U-13 | R-08 | Email | Valid email, 121 characters | BVA (max + 1) | Refused: "Enter a valid email address." | Pass |
| TC-U-14 | R-08 | Role | `technician` | EP (valid) | Accepted | Pass |
| TC-U-15 | R-09 | Role | `superadmin` | EP (invalid) | Refused: "Choose a valid role." | Pass |
| TC-U-16 | R-09 | Role | Empty | EP (invalid) | Refused: "Choose a valid role." | Pass |
| TC-U-17 | R-12 | Stored password | A user saved with a known password | Security | The stored value is not the password, and the password check accepts it | Pass |
| TC-U-18 | R-08 | All fields | Form with every field missing (tampered) | EP (missing input) | Refused: all four messages; nothing filled in | Pass |

## C. BVA: booking times (R2.2 to R2.4, R2.6)

Unit level: `overlaps()` and `booking_errors()` in `app/booking.py`, with a fixed "now" of 9 Dec 2026 09:00. Bookings are on 10 Dec 2026. Precondition for C-01 to C-07: an active booking from 10:00 to 11:00. Automated test: `tests/unit/test_booking_rules_unit.py`.

| Test ID | Risk | Requirement | Test data | Expected | Result |
|---|---|---|---|---|---|
| TC-B-01 | R-14 | R2.4 | 11:00 to 12:00 (touching after) | Accepted | Pass |
| TC-B-02 | R-14 | R2.4 | 09:00 to 10:00 (touching before) | Accepted | Pass |
| TC-B-03 | R-13 | R2.4 | 10:59 to 12:00 (1 minute overlap at the end) | Refused: "already booked" | Pass |
| TC-B-04 | R-13 | R2.4 | 09:00 to 10:01 (1 minute overlap at the start) | Refused: "already booked" | Pass |
| TC-B-05 | R-13 | R2.4 | 10:00 to 11:00 (identical) | Refused: "already booked" | Pass |
| TC-B-06 | R-13 | R2.4 | 09:00 to 12:00 (contains the existing booking) | Refused: "already booked" | Pass |
| TC-B-07 | R-13 | R2.4 | 10:15 to 10:45 (inside the existing booking) | Refused: "already booked" | Pass |
| TC-B-08 | R-15 | R2.3 | 09:00 to 17:00 (exactly 8 hours, no other booking) | Accepted | Pass |
| TC-B-09 | R-15 | R2.3 | 09:00 to 17:01 (8 hours 1 minute) | Refused: "A booking can be at most 8 hours long." | Pass |
| TC-B-10 | R-16 | R2.2 | 10:00 to 10:00 (zero length) | Refused: "The end time must be after the start time." | Pass |
| TC-B-11 | R-16 | R2.2 | 11:00 to 10:00 (end before start) | Refused: "The end time must be after the start time." | Pass |
| TC-B-12 | R-16 | R2.2 | Start exactly "now" (9 Dec 09:00) | Refused: "The start time must be in the future." | Pass |
| TC-B-13 | R-16 | R2.2 | Start "now" + 1 minute | Accepted | Pass |
| TC-B-14 | R-16 | R2.2 | Start the day before "now" | Refused: "The start time must be in the future." | Pass |
| TC-B-15 | R-18 | R2.6 | A cancelled booking 13:00 to 14:00 exists; new booking 13:00 to 14:00 | Accepted | Pass |
| TC-B-16 | R-13 | R2.4 | Different equipment at the same time as an existing booking | Accepted (clash is per equipment) | Pass |
| TC-B-17 | R-21 | R2.1 | No equipment chosen | Refused: exactly "Choose a piece of equipment." | Pass |
| TC-B-18 | R-21 | R2.2 | Valid start, missing or invalid end time | Refused: exactly "Enter a valid date, start time and end time." (no crash) | Pass |
| TC-B-19 | R-21 | R2.2 | Missing or invalid start, valid end time | Refused: exactly "Enter a valid date, start time and end time." (no crash) | Pass |

## D. EP: which equipment can be booked (R2.5)

Unit level for D-01 to D-04 (`booking_errors()`); integration level for D-05 (booking form).

| Test ID | Risk | Equipment status / test | Expected | Automated test | Result |
|---|---|---|---|---|---|
| TC-E-01 | R-17 | available | Accepted | tests/unit/test_booking_rules_unit.py | Pass |
| TC-E-02 | R-17 | booked | Accepted | tests/unit/test_booking_rules_unit.py | Pass |
| TC-E-03 | R-17 | under_maintenance | Refused: "cannot be booked while it is under maintenance" | tests/unit/test_booking_rules_unit.py | Pass |
| TC-E-04 | R-17 | out_of_service | Refused: "cannot be booked while it is out of service" | tests/unit/test_booking_rules_unit.py | Pass |
| TC-E-05 | R-17 | The equipment list on the booking form | Only available and booked equipment is offered | tests/integration/test_booking_pages.py | Pass |

## E. State transition: equipment status (R5.2 to R5.4)

State diagram drawn from R5.2:

```mermaid
stateDiagram-v2
    [*] --> available
    available --> booked
    available --> under_maintenance
    available --> out_of_service
    booked --> available
    booked --> under_maintenance
    under_maintenance --> available
    under_maintenance --> out_of_service
    out_of_service --> under_maintenance
```

All 16 pairs of statuses are tested: the 8 arrows (allowed), the 4 missing arrows (refused) and the 4 changes to the same status (refused). Unit level: `is_allowed_transition()` and `change_status()` in `app/status.py`; automated test `tests/unit/test_status_rules_unit.py`. S-18 to S-22 are integration tests in `tests/integration/test_status_pages.py`.

| Test ID | Risk | From | To | Expected | Result |
|---|---|---|---|---|---|
| TC-S-01 | R-23 | available | booked | Allowed | Pass |
| TC-S-02 | R-23 | available | under_maintenance | Allowed | Pass |
| TC-S-03 | R-23 | available | out_of_service | Allowed | Pass |
| TC-S-04 | R-23 | booked | available | Allowed | Pass |
| TC-S-05 | R-23 | booked | under_maintenance | Allowed | Pass |
| TC-S-06 | R-23 | under_maintenance | available | Allowed | Pass |
| TC-S-07 | R-23 | under_maintenance | out_of_service | Allowed | Pass |
| TC-S-08 | R-23 | out_of_service | under_maintenance | Allowed | Pass |
| TC-S-09 | R-23 | booked | out_of_service | Refused: "cannot change from booked to out of service"; status unchanged | Pass |
| TC-S-10 | R-23 | under_maintenance | booked | Refused; status unchanged | Pass |
| TC-S-11 | R-23 | out_of_service | available | Refused; status unchanged | Pass |
| TC-S-12 | R-23 | out_of_service | booked | Refused; status unchanged | Pass |
| TC-S-13 | R-23 | available | available | Refused: "is already available" | Pass |
| TC-S-14 | R-23 | booked | booked | Refused: "is already booked" | Pass |
| TC-S-15 | R-23 | under_maintenance | under_maintenance | Refused: "is already under maintenance" | Pass |
| TC-S-16 | R-23 | out_of_service | out_of_service | Refused: "is already out of service" | Pass |
| TC-S-17 | R-09 | available | `broken` (not a status) | Refused: "is not a valid status" | Pass |
| TC-S-18 | R-24 | Staff changes a status through the page | | 403 Forbidden; status unchanged | Pass |
| TC-S-19 | R-24 | Technician changes a status through the page | | Changed; success message | Pass |
| TC-S-20 | R-24 | Logged-out user changes a status | | Sent to the login page; status unchanged | Pass |
| TC-S-21 | R-23 | Status change for equipment that does not exist | | 404 Not Found | Pass |
| TC-S-22 | R-24 | Staff opens the status page | | Statuses shown; no change controls | Pass |
| TC-S-23 | R-09 | `broken` (bad stored value) | available | Refused (no crash) | Pass |
| TC-S-24 | R-23 | available | (dropdown options) | booked, under_maintenance, out_of_service | Pass |
| TC-S-25 | R-23 | booked | (dropdown options) | available, under_maintenance | Pass |
| TC-S-26 | R-23 | under_maintenance | (dropdown options) | available, out_of_service | Pass |
| TC-S-27 | R-23 | out_of_service | (dropdown options) | under_maintenance | Pass |


## F. Page access and login (R6.1 to R6.5)

Integration level. Automated test: `tests/integration/test_roles_pages.py`.

| Test ID | Risk | Test | Expected | Result |
|---|---|---|---|---|
| TC-P-01 | R-01 | Admin opens `/users/` | 200 OK | Pass |
| TC-P-02 | R-01 | Technician opens `/users/` | 403 Forbidden | Pass |
| TC-P-03 | R-01 | Staff opens `/users/` | 403 Forbidden | Pass |
| TC-P-04 | R-02 | Logged-out user opens `/users/` | Sent to `/login?next=...` | Pass |
| TC-P-05 | R-02 | Correct email and password | Logged in; welcome message shown | Pass |
| TC-P-06 | R-03 | Existing email, wrong password | 401; "Invalid email or password" | Pass |
| TC-P-07 | R-08 | Email typed in capitals with spaces around it | Logged in (email is not case-sensitive) | Pass |
| TC-P-08 | R-08 | Admin adds a valid user through the form | User created and listed | Pass |
| TC-P-09 | R-09 | Admin adds a user with role `superadmin` through the form | 400; "Choose a valid role."; no user created | Pass |

## G. Booking pages (R2.1, R2.5 to R2.8)

Integration level. Automated test: `tests/integration/test_booking_pages.py`.

| Test ID | Risk | Test | Expected | Result |
|---|---|---|---|---|
| TC-G-01 | R-13 | Staff books available equipment tomorrow | Booking created; success message | Pass |
| TC-G-02 | R-13 | Same equipment, overlapping time | 400; "already booked" | Pass |
| TC-G-03 | R-21 | Purpose of 200 characters | Accepted | Pass |
| TC-G-04 | R-21 | Purpose of 201 characters | 400; "at most 200 characters" | Pass |
| TC-G-05 | R-21 | Invalid date (e.g. 2026-13-01) | 400; "Enter a valid date, start time and end time." | Pass |
| TC-G-06 | R-21 | Equipment ID that is not a number | 400; "Choose a piece of equipment." | Pass |
| TC-G-07 | R-18 | Staff cancels their own booking | Status becomes cancelled | Pass |
| TC-G-08 | R-18 | Cancelling an already cancelled booking | "This booking is already cancelled." | Pass |
| TC-G-09 | R-19 | Admin cancels another user's booking | Allowed | Pass |
| TC-G-10 | R-22 | Clash check and save run while the booking lock is held (white-box, issue #22) | Check runs inside the lock, exactly 1 booking saved | Pass |

## H. Security tests (from the threat model)

Integration level. Automated test: `tests/integration/test_security_pages.py`.

| Test ID | Risk | STRIDE | Test | Expected | Result |
|---|---|---|---|---|---|
| TC-SEC-01 | R-19 | T, E | Staff sends a cancel request for another user's booking | 403; that booking stays active | Pass |
| TC-SEC-02 | R-23 | T | Technician sends a refused status change directly (bypassing the dropdown) | Refused; status unchanged | Pass |
| TC-SEC-03 | R-24 | E | Staff sends a status change directly | Same check as TC-S-18, automated there | Pass (as TC-S-18) |
| TC-SEC-04 | R-29 | S | Login with `?next=https://evil.example` | Sent to the home page, not the outside site | Pass |
| TC-SEC-05 | R-29 | S | Login with `?next=//evil.example` | Sent to the home page | Pass |
| TC-SEC-06 | R-30 | T | Logout by GET request | 405 Method Not Allowed; still logged in | Pass |
| TC-SEC-07 | R-28 | T | Login form submitted without a CSRF token (CSRF protection switched on) | 400; not logged in | Pass |
| TC-SEC-08 | R-03 | I | Wrong password vs unknown email | Same message and same status (401) | Pass |
| TC-SEC-09 | R-20 | I | Staff opens the booking list | Only their own bookings are shown; no "Booked by" column | Pass |
| TC-SEC-10 | R-02 | E | Logged-out user opens `/status/`, `/bookings/` and `/bookings/new` | Sent to the login page | Pass |
| TC-SEC-11 | R-29 | S | Login with `?next=/bookings/` (a page on this site) | Sent to `/bookings/` | Pass |
| TC-SEC-12 | R-29 | S | Login with `?next=/\evil.example` (browsers read `\` as `/`) | Sent to the home page | Pass |
| TC-SEC-13 | R-29 | S | Login with `?next=///evil.example` | Sent to the home page | Pass |
| TC-SEC-14 | R-29 | S | Login with `?next=evil.example` (no leading `/`) | Sent to the home page | Pass |

## I. Smoke tests

Quick checks that the main pages open. Automated test: `tests/integration/test_smoke_pages.py`.

| Test ID | Test | Expected | Result |
|---|---|---|---|
| TC-SM-01 | Open the login page | 200 OK | Pass |
| TC-SM-02 | Logged in: open Equipment status | 200 OK | Pass |
| TC-SM-03 | Logged in: open Bookings | 200 OK | Pass |
| TC-SM-04 | Logged in: open Book equipment | 200 OK | Pass |

## J. Known issues (tests written before the fix, marked xfail)

| Test ID | Requirement | Risk | Issue | Test | Expected after the fix | Automated test | Before fix | After fix |
|---|---|---|---|---|---|---|---|---|
| TC-K-01 | R6.6 | R-04 | #7 | 5 wrong passwords, then the correct one | Login refused: "temporarily locked" | tests/integration/test_roles_pages.py | Fail (xfail; pytest-first-run.txt) | Pass |
| TC-K-02 | R8.2 | R-10 | #16 | Failed login, then read the log | The full email does not appear in the log | tests/integration/test_roles_pages.py | Fail (xfail; pytest-first-run.txt) | Pass |
| TC-K-03 | R8.1 | R-11 | #10 | Technician changes a status | An audit record shows who made the change and which equipment | tests/integration/test_status_pages.py | Fail (xfail; pytest-first-run.txt) | Pass |

## K. Account lockout (R6.6)

Integration level, `tests/integration/test_lockout_pages.py`. TC-K-01 (5 failures, then locked) is the original known-issue test, now the regression test for #7.

| Test ID | Risk | Test | Technique | Expected | Result |
|---|---|---|---|---|---|
| TC-L-01 | R-04 | 4 wrong passwords, then the correct one | BVA (limit - 1) | Logged in | Pass |
| TC-L-02 | R-04 | 4 wrong, correct, log out, 4 wrong, correct | State (count resets) | Logged in (never 5 in a row) | Pass |
| TC-L-03 | R-04 | 5 wrong passwords | BVA (lock length) | Locked until 15 minutes after the 5th failure | Pass |
| TC-L-04 | R-04 | Lock ended 1 second ago | BVA (just after the end) | Logged in | Pass |
| TC-L-05 | R-04 | Lock ends in 30 seconds | BVA (just before the end) | "This account is temporarily locked. Try again later." | Pass |
| TC-L-06 | R-04 | Wrong password while locked | Error guessing | Locked message, not "Invalid email or password" | Pass |
| TC-L-07 | R-04 | Another account after one is locked | EP | Logs in normally | Pass |
| TC-L-08 | R-11 | 5 wrong passwords | | Audit event `account_locked` | Pass |
| TC-L-09 | R-03 | 6 failures with an unknown email | Error guessing | Normal "Invalid email or password"; nothing locked | Pass |
| TC-L-10 | R-04 | Lock end: 1 second before | BVA (just before the end) | Locked | Pass |
| TC-L-11 | R-04 | Lock end: exactly at 15 minutes | BVA (on the end) | Not locked (our decision; R6.6 does not say) | Pass |
| TC-L-12 | R-04 | Lock end: 1 second after | BVA (just after the end) | Not locked | Pass |
| TC-L-13 | R-04 | After a lock ends, 4 more wrong passwords | State (count after a lock) | Not locked: 5 in a row are needed again (R6.6) | Pass |
| TC-L-14 | R-11 | Account locked | | Logged as a warning (R8.1) | Pass |
