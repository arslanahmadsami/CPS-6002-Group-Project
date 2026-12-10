# Release decision

**Version:** v2 (10 December 2026),
**Prepared by:** Arslan. The release decision was planned as shared work, Alroy did not take part yet.

## 1. What is being decided

Whether the Laboratory Equipment and Maintenance Management System can be released for use in the lab, based on the test evidence. Two scopes are judged separately:

- **Full system:** all 8 areas in the brief (R1 to R8).
- **Delivered scope:** login and roles (R6), booking (R2), equipment status (R5), audit trail and logging (R8.1, R8.2).

## 2. Exit criteria and evidence

| # | Exit criterion | Target | Result | Evidence | Met? |
|---|---|---|---|---|---|
| 1 | Required features implemented | All 8 areas (R1 to R8) | 4 areas delivered (R2, R5, R6, R8). Inventory (R1), fault reporting (R3), maintenance (R4) and reports (R7) were not delivered | `docs/requirements.md`, repository | **No** for the full system, yes for the delivered scope |
| 2 | Automated tests pass | 100% | 200 pytest tests pass (CI and local), 24 E2E scenarios (26 runs) pass in Edge and Electron locally, Chrome in CI | CI runs on `main`, `docs/evidence/step16-coverage-after.txt`, `docs/evidence/cucumber-report-edge.html` | Yes |
| 3 | Every test case has a result and is traced to a risk and requirement | All | All test cases pass, links per requirement in the matrix | `docs/traceability-matrix.md` | Yes |
| 4 | Branch coverage | At least 85% (CI gate) | 95% | `docs/evidence/step16-coverage-after.txt` | Yes |
| 5 | Mutation score on the rule functions | At least 90% (CI gate) | 98.3%: 229 of 233 killed, the other 4 are 3 equivalent mutants and 1 unused code path | `docs/evidence/mutation-after.md`, `docs/mutation-testing.md` | Yes |
| 6 | No open High risk | 0 | 0. v1 had 4: R-01 tested with no defect, R-04, R-10, R-11 fixed and regression-tested | `docs/risk-register.md` (v3) | Yes |
| 7 | Every remaining Medium risk accepted with a reason, or fixed before release | All | 8 accepted (R-05, R-06, R-07, R-09, R-25, R-26, R-32, R-34), R-27 cannot be tested (inventory not delivered), R-37 to be fixed before release (condition 6) | `docs/risk-register.md` (v3) | Yes, with condition 6 |
| 8 | Defects found are fixed and regression-tested | All High and Medium defects | #7, #10, #16 and #22 fixed, each with a test that failed before the fix and passes after, #23 fixed by configuration and re-measured | GitHub issues and pull requests | Yes |
| 9 | Security scans | No High or Medium findings | Bandit: 0 issues. pip-audit: no known vulnerabilities (9 December) | `docs/evidence/bandit.txt`, `docs/evidence/pip-audit.txt` | Yes |
| 10 | Performance (hypotheses written before testing) | 95th percentile under 500 ms with 0% errors at 10 and 50 users, under 1000 ms at 100 users | 10 users: 28 ms, 50 users: 26 ms, 0% errors. 100 users: 0.1% timeouts with the default server settings, 142 ms and 0% errors with `--connection-limit=200` | `docs/performance-test-plan.md` | Yes, with condition 1 |
| 11 | No double-booking under concurrent use (R2.4) | 0 double-bookings | 0 of 10 runs after the fix (8 of 10 before) | `docs/evidence/race-counts-after.txt`, TC-G-10 | Yes, with condition 1 |
| 12 | Exploratory and accessibility findings (WCAG 2.2 AA) | No High finding left open | 0 High. 1 new Medium: the home page promises features that are not in the app (EX-08, R-37). Lighthouse 100 on all 5 pages, the booking journey works with the keyboard only, readable at 200% zoom. Other findings Low | `docs/exploratory-testing.md`, `docs/accessibility-usability-check.md`, `docs/evidence/step17-lighthouse-*.html` | Yes, with condition 6 |

## 3. Decision

**Full system: No-go.** Half of the required areas (R1, R3, R4, R7) were not delivered, so the system does not meet its requirements, whatever the results for the rest.

**Delivered scope: Go, with conditions.** All exit criteria for this scope are met, no High risk remains, and every remaining Medium risk has been accepted with a reason or must be fixed before release (condition 6).

**Conditions:**

1. Run the app as **one** waitress process with `--connection-limit=200`. Several processes would bring back double-booking (R-34), and more than 200 simultaneous users were not tested (R-31).
2. Set `SECRET_KEY` as an environment variable. Without it a new key is made at every start, which logs everyone out.
3. Serve the app over HTTPS and mark the session cookie as secure (`SESSION_COOKIE_SECURE`). The tests ran over plain HTTP, so this was not tested, it comes from reviewing `config.py`.
4. Tell the lab about the accepted limitations: no logout after inactivity (R-05), length-only password rule (R-06), users cannot be edited or deactivated (R-07), bookings stay active when equipment goes out of service (R-25), and the "booked" status is not linked to real bookings (R-26).
5. Re-run the full CI pipeline (lint, tests with the coverage gate, security scans, E2E, mutation testing) on the commit that is released.
6. Change the home page text so it describes only what the app does (EX-08, R-37).

**Recommended, not required for release:** friendly 400 and 405 pages (EX-01, EX-07), check in Edge whether Back after logout shows a cached page (R-36, EX-06), show booking errors next to their fields (A11Y-01).

## 4. What would change the decision

- A High finding from further testing (for example a cached page with personal data after logout in Edge, R-36): **No-go** for the delivered scope until it is fixed and re-tested.
- Running several server processes or expecting more than 200 users at once: test again first (concurrency and load).
- Delivery of the missing features: they must be tested to the same standard (risk register, test cases, CI gates) before the full system can be released.

## 5. Limitations of the evidence

- Performance was measured on one laptop running both JMeter and the app, so the absolute times are only indicative.
- A race condition cannot be proved absent: the fix is supported by 10 clean runs (after 8 failing runs out of 10 before) and by a test that checks the cause (TC-G-10).
- Mutation testing does not change page functions or module-level tables (see `docs/mutation-testing.md`).
- Bandit and pip-audit only find known patterns and known vulnerable packages, no dynamic scan of the running site was made.
- Accessibility was checked with Lighthouse and the keyboard only, in one browser engine (Chromium), without a screen reader.
- The exploratory sessions were short (about 6 minutes each, driven through the browser) and covered the booking, status and user pages only.
