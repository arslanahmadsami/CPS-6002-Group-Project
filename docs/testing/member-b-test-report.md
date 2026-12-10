# Member B: test summary report

Scope: equipment inventory and search (1), fault reporting (3), maintenance
scheduling and overdue detection (4), reporting (7). Requirements R1, R3, R4 and
R7 in `docs/requirements.md`. Date of final run: 2026-12-08.

These four features had not been built yet, so they were built first (with AI
assistance, see `docs/ai-use-log.md`) and then tested.

## Results

| Quadrant / activity | Where | Tests | Result |
|---|---|---|---|
| Q1 Unit: validation (EP/BVA), overdue calculation (date boundaries), fault decision table, report totals | `tests/unit/` | 266 | all pass |
| Q2 Functional / integration: pages, permissions (13 pages x 3 roles + visitor), fault → maintenance → status workflow, data persistence | `tests/integration/` | 84 | all pass |
| Q2 End-to-end journeys in Chrome (Playwright) | `tests/e2e/test_journeys.py` | 7 | all pass |
| Q3 Accessibility: axe WCAG 2.2 AA scans, keyboard and 320 px checks | `tests/e2e/test_accessibility.py` | 33 | all pass (0 axe violations on 22 scans) |
| Q3 Usability review | `member-b-accessibility-usability.md` | 10 findings | 2 fixed, 3 open |
| Q4 Load experiments (Locust, 10 to 400 users) | `perf/` | 6 runs | target met at 50 users (p95 56 ms, 0 errors); levels off at about 80 req/s |
| Q4 Data volume | `perf/data_volume.py` | 4 sizes | lists slow down with data (DEF-B04) |
| Q4 Restart and failure | `tests/reliability/` | 5 | all pass |
| Coverage (statements + branches) | `member-b-coverage-mutation.md` | | 100% for all Member B modules |
| Mutation analysis (mutmut) | same | 916 mutants | 90.9% → 98.4%; remaining 15 are equivalent |

Total Member B automated tests: 395 (`pytest` runs 355 of them plus the group's
earlier 4; `pytest -m browser` runs the 40 browser tests). Lint (`ruff check .`) passes.

## Defects

10 product defects and 5 test defects are in `member-b-defects.md`.
Product defects: 5 fixed (DEF-B01, B02, B03, B07, B09), each with a regression
test; 5 open (DEF-B04 pagination, B05 server capacity, B06 bookings on faulty
equipment, B08 period field messages, B10 delete without confirmation).
All test defects were fixed (TD-B01 to TD-B05); TD-B06, a browser test that failed once in 10 runs, has a likely fix but should be watched in CI.

How each was found:

| Found by | Defects |
|---|---|
| Decision-table design review | DEF-B01 |
| axe-core | DEF-B02 |
| Screenshot / usability review | DEF-B07, DEF-B09, DEF-B10 |
| Reliability (failure) tests | DEF-B03 |
| Locust and data-volume experiments | DEF-B04, DEF-B05 |
| Playwright journey | DEF-B08 |
| Code review | DEF-B06 |
| Mutation analysis (weak tests) | TD-B03, TD-B04 |

## How to run

```
pip install -r requirements-dev.txt
ruff check .
pytest --cov=app --cov-branch --cov-report=term-missing   # Q1, Q2, Q4 reliability, coverage
python -m playwright install chromium
pytest -m browser                                          # Q2 journeys, Q3 accessibility
pip install -r requirements-qa.txt
SEED_PASSWORD=choose-one perf/run_experiments.sh 60        # Q4 load experiments
python perf/data_volume.py                                 # Q4 data volume
mutmut run && mutmut results                               # mutation analysis
```

## Limits of this testing

- Load tests ran the development server on one machine together with Locust,
  so absolute numbers would differ on a real server.
- The usability review is an expert walkthrough, not a test with real users;
  a short script for one is included.
- axe finds only part of WCAG problems; the keyboard checks cover more, but a
  screen-reader walkthrough (NVDA or VoiceOver) has not been done.
- Dates are tested with a fixed "today" in unit tests; the pages use the real date.
