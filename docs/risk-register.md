# Risk register

**Version:** v3 (10 December 2026): v2 re-scored the risks after testing; v3 adds the findings of the exploratory sessions and the accessibility check (R-35 to R-37). v1 (8 December 2026) was written before testing; its scores are kept in the "v1 score" column.
**Areas covered:** user roles (R6), booking (R2), equipment status (R5), security and audit (R8.1, R8.2)

## How risks are scored

- **Likelihood (L):** 1 = very unlikely, 2 = unlikely, 3 = possible, 4 = likely, 5 = almost certain or already observed
- **Impact (I):** 1 = cosmetic, 2 = minor inconvenience, 3 = wrong data or a blocked task, 4 = security or data-integrity problem, 5 = serious breach or data loss
- **Score** = L x I. **High:** 15 to 25. **Medium:** 8 to 14. **Low:** 1 to 7.
- High risks are tested first and most deeply. The register is re-scored after testing (v2) and before the release decision (v3).
- **Status:** Open (not yet tested), Closed (tested, no defect), Mitigated (defect fixed and regression-tested), Accepted (residual risk, not fixed in this release)
- **After testing (L, I, Score, Priority columns):** the impact stays the same; the likelihood drops to 1 when passing tests cover the risk, not to 0, because tests cannot prove that a defect is absent. Accepted risks keep their likelihood.
- Test case IDs are in `docs/test-cases/arslan-test-cases.md` and `docs/test-cases/shared-test-cases.md`; results and links per requirement are in `docs/traceability-matrix.md`.

## Risks

| ID | Risk (what could go wrong) | Requirement | Source | v1 score (L x I) | Tested by | Outcome after testing | Issue | Status | L | I | Score | Priority |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R-01 | A staff or technician user can do admin-only actions, e.g. open the Users page | R6.2 | Requirements | 3 x 5 = 15 | TC-R-01 to TC-R-30, TC-R-32, TC-R-33, TC-P-01 to TC-P-03 | All role and action combinations and page access per role pass; no defect. Mutation: 17 of 18 `can` mutants killed (1 equivalent) | | Closed | 1 | 5 | 5 | Low |
| R-02 | Pages can be used without logging in | R6.1, R6.3 | Requirements | 2 x 5 = 10 | TC-R-31, TC-P-04, TC-P-05, TC-SEC-10; E2E: Access by role | Logged-out access to every page sends the user to the login page; no defect | | Closed | 1 | 5 | 5 | Low |
| R-03 | Login messages reveal which email addresses have accounts | R6.4 | Requirements | 2 x 3 = 6 | TC-P-06, TC-SEC-08, TC-L-09 | Same message and status (401) for a wrong password and an unknown email; no defect. The locked message partly undoes this (R-33) | | Closed | 1 | 3 | 3 | Low |
| R-04 | Brute-force password guessing: no lockout after repeated failed logins | R6.6 | Code review | 5 x 5 = 25 | TC-K-01, TC-L-01 to TC-L-07, TC-L-10 to TC-L-13; E2E: Logging in | Defect confirmed (#7). Fixed: 5 failures in a row lock the account for 15 minutes (R6.6). Known-issue test now passes; lockout BVA and state tests pass; checked by hand on the running app | #7 | Mitigated | 1 | 5 | 5 | Low |
| R-05 | An unattended logged-in computer can be used by someone else: no inactivity timeout | R6.1 | Code review | 4 x 3 = 12 | Manual check | Confirmed in review; not fixed in this release | #8 | Accepted | 4 | 3 | 12 | Medium |
| R-06 | Weak passwords accepted: the only rule is length (e.g. "aaaaaaaa") | R6.5 | Code review | 4 x 3 = 12 | TC-U-06, TC-U-07 | Length limit tested at 7 and 8 characters; no complexity rule. Not fixed in this release | #14 | Accepted | 4 | 3 | 12 | Medium |
| R-07 | Admins cannot edit, deactivate or reset users, so leavers keep access | R6.5 | Code review | 3 x 3 = 9 | Manual check | Confirmed in review; user editing is out of scope for this release | #15 | Accepted | 3 | 3 | 9 | Medium |
| R-08 | Invalid data accepted by the Add user form | R6.5 | Requirements | 3 x 3 = 9 | TC-U-01 to TC-U-14, TC-U-18, TC-P-07, TC-P-08 | EP and BVA on every field pass; no defect. Mutation testing showed a form with missing fields was never tested; test added (TC-U-18) | | Closed | 1 | 3 | 3 | Low |
| R-09 | Invalid roles or statuses accepted, because the database does not enforce allowed values | R6.2, R5.1 | Code review | 3 x 4 = 12 | TC-U-15, TC-U-16, TC-S-17, TC-S-23, TC-P-09 | The forms and rules refuse invalid roles and statuses, and an unknown stored status is refused without a crash; the database itself still accepts any value (#3) | #3 | Accepted | 2 | 4 | 8 | Medium |
| R-10 | The email typed at login (or a password typed by mistake) is written to the log | R8.2 | Code review | 5 x 3 = 15 | TC-K-02, TC-A-01 to TC-A-06, TC-A-08 to TC-A-10 | Defect confirmed (#16). Fixed in Step 11: emails masked, users identified by id in logs. Known-issue test now passes; log file checked by hand | #16 | Mitigated | 1 | 3 | 3 | Low |
| R-11 | No lasting audit trail: nobody can prove who changed a status | R8.1 | Code review | 5 x 3 = 15 | TC-K-03, TC-L-08, TC-L-14, TC-A-07, TC-A-08, TC-A-11 to TC-A-16 | Defect confirmed (#10). Fixed in Step 11: `audit_events` table and log file with request IDs. Known-issue test now passes | #10 | Mitigated | 1 | 3 | 3 | Low |
| R-12 | Passwords stored in plain text | R6.1 | Requirements | 1 x 5 = 5 | TC-U-17 | Stored value is a hash, not the password; no defect | | Closed | 1 | 5 | 5 | Low |
| R-13 | An overlapping booking is accepted | R2.4 | Requirements | 3 x 4 = 12 | TC-B-03 to TC-B-07, TC-B-16, TC-G-01, TC-G-02; E2E: Equipment booking | All overlap boundaries refused, clash is per equipment, clash through the form refused; no defect | | Closed | 1 | 4 | 4 | Low |
| R-14 | A back-to-back booking is wrongly refused | R2.4 | Requirements | 3 x 2 = 6 | TC-B-01, TC-B-02 | Back-to-back bookings accepted; no defect | | Closed | 1 | 2 | 2 | Low |
| R-15 | A booking longer than 8 hours is accepted | R2.3 | Requirements | 2 x 2 = 4 | TC-B-08, TC-B-09 | 8 hours accepted, 8 hours 1 minute refused; no defect | | Closed | 1 | 2 | 2 | Low |
| R-16 | A booking in the past, of zero length or ending before it starts is accepted | R2.2 | Requirements | 2 x 3 = 6 | TC-B-10 to TC-B-14 | Past, zero-length and reversed bookings refused; no defect | | Closed | 1 | 3 | 3 | Low |
| R-17 | Equipment under maintenance or out of service can be booked | R2.5 | Requirements | 2 x 3 = 6 | TC-E-01 to TC-E-05 | Only available and booked equipment can be booked; no defect | | Closed | 1 | 3 | 3 | Low |
| R-18 | Cancelled bookings still block the time | R2.6 | Requirements | 2 x 2 = 4 | TC-B-15, TC-G-07, TC-G-08 | A cancelled booking no longer blocks the time; no defect | | Closed | 1 | 2 | 2 | Low |
| R-19 | A user can cancel someone else's booking by changing the booking number (IDOR) | R2.6 | Threat model | 3 x 4 = 12 | TC-G-09, TC-SEC-01, TC-A-13; E2E: Cancelling a booking | Cancel request for another user's booking refused (403), booking stays active; also checked through the form in E2E; no defect | | Closed | 1 | 4 | 4 | Low |
| R-20 | Staff can see other people's bookings | R2.8 | Requirements | 2 x 3 = 6 | TC-SEC-09 | Staff see only their own bookings; no defect | | Closed | 1 | 3 | 3 | Low |
| R-21 | Invalid booking input (bad date, purpose over 200 characters, unknown equipment) is accepted or crashes the page | R2.7 | Requirements | 2 x 2 = 4 | TC-B-17 to TC-B-19, TC-G-03 to TC-G-06 | Invalid input refused with 400 and a message, no crash; mutation testing added the one-time-missing cases (TC-B-17 to TC-B-19) | | Closed | 1 | 2 | 2 | Low |
| R-22 | Double-booking when many users book the same slot at the same moment | R2.4 | Threat model | 3 x 4 = 12 | TC-G-10; JMeter TC-CON-01 (10 runs before, 10 after) | Defect found (#22): double-booking in 8 of 10 JMeter runs, up to 4 bookings for one slot. Fixed with a booking lock: 0 of 10 runs after the fix; regression test TC-G-10. Holds for one server process only (R-34) | #22 | Mitigated | 1 | 4 | 4 | Low |
| R-23 | A status change not allowed by the rules is accepted | R5.2, R5.3 | Requirements | 3 x 3 = 9 | TC-S-01 to TC-S-16, TC-S-21, TC-S-24 to TC-S-27, TC-SEC-02, TC-A-15; E2E: Equipment status | All 16 status pairs and the dropdown options pass; tampered form refused; no defect. Mutation testing showed the dropdown options were untested; tests added (TC-S-24 to TC-S-27) | | Closed | 1 | 3 | 3 | Low |
| R-24 | Staff or a logged-out user can change a status | R5.4 | Requirements | 2 x 4 = 8 | TC-S-18 to TC-S-20, TC-S-22, TC-SEC-03; E2E: Equipment status | Staff and logged-out users cannot change a status; no defect | | Closed | 1 | 4 | 4 | Low |
| R-25 | Bookings stay active when equipment goes out of service or under maintenance | R2.5, R5 | Code review | 4 x 3 = 12 | Manual check | Confirmed in review; not fixed in this release | #11 | Accepted | 4 | 3 | 12 | Medium |
| R-26 | "Booked" status is not linked to real bookings, so the status page can mislead | R5.1 | Code review | 5 x 2 = 10 | Manual check | Confirmed in review; not fixed in this release | #12 | Accepted | 5 | 2 | 10 | Medium |
| R-27 | Deleting equipment also deletes its bookings, faults and maintenance history | R1, R8 | Code review | 3 x 4 = 12 | - | Not tested: equipment deletion belongs to the inventory feature (R1), which was not delivered | #4 | Open (feature not delivered) | 3 | 4 | 12 | Medium |
| R-28 | Forms can be submitted from another website (CSRF) | R6.1 | Threat model | 2 x 4 = 8 | TC-SEC-07 | Form without a CSRF token refused; no defect | | Closed | 1 | 4 | 4 | Low |
| R-29 | Login redirects to an outside website through ?next= (open redirect) | R6.1 | Threat model | 2 x 3 = 6 | TC-SEC-04, TC-SEC-05, TC-SEC-11 to TC-SEC-14 | Outside addresses refused, including the `/\` and `///` tricks; pages on this site are followed; no defect | | Closed | 1 | 3 | 3 | Low |
| R-30 | Logout can be triggered by a link (GET request) | R6.1 | Threat model | 2 x 1 = 2 | TC-SEC-06 | Logout by GET refused (405); no defect | | Closed | 1 | 1 | 1 | Low |
| R-31 | Pages become too slow under load | R8 | Threat model | 2 x 3 = 6 | JMeter TC-PERF-01 to TC-PERF-04 | 10 and 50 users: 0% errors, 95th percentile under 30 ms. 100 users: 0.1% of requests timed out because waitress accepts 100 connections by default (#23). With `--connection-limit=200`: 0% errors, 95th percentile 142 ms. More than 200 users not tested | #23 | Mitigated | 2 | 3 | 6 | Low |
| R-32 | Someone locks a colleague's account on purpose with 5 wrong passwords (denial of service) | R6.6 | Lockout fix | - | TC-L-07 | Other accounts are not affected; the lock itself is the intended behaviour. Per-address limits or a CAPTCHA would reduce it | | Accepted | 3 | 3 | 9 | Medium |
| R-33 | The locked message shows that an email has an account (enumeration) | R6.4, R6.6 | Lockout fix | - | TC-L-09 | Unknown emails are never locked, so the message differs; a trade-off of the lockout | | Accepted | 3 | 2 | 6 | Low |
| R-34 | Double-booking returns if the app runs as several server processes (the booking lock only works inside one process) | R2.4 | Double-booking fix | - | - | Not tested: the app is deployed as one waitress process with several threads. A database-level rule would be needed for several processes | #22 | Accepted (deployment condition) | 2 | 4 | 8 | Medium |
| R-35 | Equipment can be reserved years ahead (no limit), blocking it for others | R2.2 | Exploratory testing (EX-02) | - | Exploratory session 1 | A booking on 1 June 2099 was accepted. R2 sets no limit, so this is a requirements gap, not a defect | | Accepted (question for the lab) | 2 | 2 | 4 | Low |
| R-36 | After logout, a browser could show a cached copy of a logged-in page on a shared computer (no `Cache-Control` header) | R6.1 | Exploratory testing (EX-06) | - | Exploratory session 1 | Not seen in Chrome: Back after logout went to the login page. Other browsers not checked yet | | Open (check in Edge) | 2 | 3 | 6 | Low |
| R-37 | Users are misled about what the system does: the home page promises inventory, fault reports and maintenance, which are not in the app | R1, R3, R4 | Exploratory testing (EX-08) | - | Exploratory session 2 | Confirmed on the home page. The fix is a one-line text change | | Open (fix before release) | 5 | 2 | 10 | Medium |
| R-38 | Error pages reveal internal details (error messages, code paths) to users | R8 | Step 11 (error pages) | - | TC-ERR-02 | The 500 page shows only "Something went wrong" and a request ID; the full error goes to the log only; no defect | | Closed | 1 | 3 | 3 | Low |

## Summary of v3

- **Exploratory sessions and accessibility check (10 December):** no High findings and no new defects in the booking, status or permission rules. Three new risks: R-35 (no limit on how far ahead a booking can be made), R-36 (cached pages after logout, to be checked in Edge) and R-37 (home page text promises features that are not in the app; Medium, to be fixed before release).
- Two accepted risks were confirmed again as visible to users: R-25 (bookings stay active when equipment goes out of service, EX-09) and R-26 ("Booked" status not linked to bookings, EX-10).
- Accessibility: Lighthouse 100 on all 5 pages, the booking journey works with the keyboard only, and the pages are readable at 200% zoom; the remaining points are Low (`docs/accessibility-usability-check.md`).
- **Still no High risks.** Medium risks: the 9 from v2 plus R-37.
- R-38 added so that the error-page test TC-ERR-02 traces to a risk (information disclosure); tested, no defect.

## Summary of v2

- **No High risks remain.** v1 had 4: R-01 was tested with no defect found (Closed); R-04, R-10 and R-11 were confirmed, fixed and regression-tested (Mitigated).
- **Defects found by testing and fixed:** the double-booking race (R-22, #22, found by the JMeter concurrency test) and the connection limit under load (R-31, #23, found by the JMeter load test). Together with the three review findings (#7, #10, #16), 5 risks are Mitigated.
- **New risks caused by the fixes:** R-32 and R-33 (trade-offs of the account lockout) and R-34 (the booking lock only works inside one server process).
- **Medium risks left (9):** R-05, R-06, R-07, R-09, R-25, R-26, R-32 and R-34 are Accepted for this release; R-27 cannot be tested because the inventory feature was not delivered. These go into the release decision (`docs/release-decision.md`).
- **Mutation testing** (`docs/mutation-testing.md`) found gaps in the tests for R-08, R-21, R-23 and R-29, not defects in the code; the missing tests were added and pass.

## Summary of v1

- **High (4):** R-01 role bypass, R-04 brute force, R-10 email in log, R-11 no audit trail; these are tested first. R-04, R-10 and R-11 are confirmed and will be fixed, with tests written before the fixes.
- **Medium (15)** and **Low (12):** covered by unit, integration, security and performance tests.
- **Accepted for this release (5):** R-05, R-06, R-07, R-25, R-26. They are recorded here as residual risks for the release decision.
