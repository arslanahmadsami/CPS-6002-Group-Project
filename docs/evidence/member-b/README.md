# Member B evidence (final run, 2026-12-08)

- `accessibility/` axe-core 4.14.1 results, one JSON per page scan (WCAG 2.2 AA tags); all have 0 violations
- `performance/` Locust results per user level (`u<users>_stats.csv`, `_failures.csv`), `summary.md`, and `data_volume.md`
- `mutation/` mutmut run 2 totals (`run2-cicd-stats.json`) and the surviving mutants of run 1 and run 2
- `coverage/coverage.xml` coverage of the non-browser test run
- `junit-pytest.xml`, `junit-browser.xml` test results

Write-ups are in `docs/testing/member-b-*.md`. Screenshots: `docs/evidence/screenshots/member-b-*.png`.
