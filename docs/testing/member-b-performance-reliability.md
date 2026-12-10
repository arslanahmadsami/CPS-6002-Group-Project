# Member B: performance and reliability (Q4)

## 1. Load experiments (Locust)

Script: `perf/locustfile.py`; runner: `perf/run_experiments.sh` (results in `reports/perf/`).

Set-up: the app as it is run in development (`flask run`, one process, threaded,
SQLite file), freshly seeded before every run. Locust and the server ran on the
same 4-CPU Linux machine, so the numbers are for comparison between runs, not a
promise for a real deployment. Each run: 60 seconds; users start at 10 per second
(20% of the users per second for 200 and 400); each user waits 1 to 3 s between actions.

User mix (3 : 1): **staff** list, search and open equipment, list faults and
report low-severity faults; **technicians** view open and overdue maintenance,
the report (1, 7, 30 or 365 days) and the CSV. A request only counts as passed
if it returns 200 *and* the expected page content (e.g. "found." on search).

Targets (our own, for a small university lab system): at 50 users, p95 under
1 s and no errors.

### Results (final run, after all fixes)

| Users | Requests | Failures | Error % | Req/s | Median ms | p95 ms | p99 ms | Max ms |
|---|---|---|---|---|---|---|---|---|
| 10 | 354 | 0 | 0.00 | 5.9 | 9 | 70 | 400 | 411 |
| 25 | 829 | 0 | 0.00 | 13.8 | 9 | 49 | 350 | 429 |
| 50 | 1671 | 0 | 0.00 | 27.9 | 9 | 56 | 360 | 436 |
| 100 | 3287 | 0 | 0.00 | 54.8 | 9 | 140 | 700 | 814 |
| 200 | 4428 | 0 | 0.00 | 73.8 | 730 | 2600 | 3800 | 6334 |
| 400 | 4707 | 7 | 0.15 | 78.4 | 2900 | 7600 | 13000 | 20917 |

An earlier run (before the last CSS and template fixes) gave very similar
numbers up to 200 users, but 469 failures (9%) at 400 users.

### What the results show

- **Target met**: at 50 users p95 is 56 ms with no errors; up to 100 users the
  median stays at 9 ms.
- **Throughput levels off at about 75 to 90 requests/s**: from 100 to 400 users
  the number of users goes up 4 times but requests/s only goes from 55 to 78.
  After that, extra users only wait longer (median 0.7 s at 200 users, 2.9 s at 400).
- **The slowest request is logging in** (p95 410 ms even at 100 users, because
  password hashing is deliberately slow). At 400 users some connections were
  reset during the login rush at the start. In run 1, 19 users never logged in
  and then failed on every page (those were redirected to the login page), which
  is why that run had 9% errors.
- No errors came from the features themselves: no 500 errors, no "database is
  locked" errors and no lost fault reports at any load.
- Recorded as DEF-B05 (capacity of the single-process server). Recommendation:
  run behind a production WSGI server with several workers, then repeat the runs.

## 2. Data volume (`perf/data_volume.py`)

Median of 5 requests per page, in-process (no network), after adding N extra
fault reports and N extra maintenance tasks to the seed data:

| Extra faults and tasks | /equipment/?q=lab | /faults/ | /maintenance/?show=all | /reports/ |
|---|---|---|---|---|
| 0 | 2 ms | 2 ms | 3 ms | 4 ms |
| 500 | 2 ms | 42 ms | 59 ms | 10 ms |
| 2000 | 2 ms | 174 ms | 195 ms | 29 ms |
| 5000 | 3 ms | 625 ms | 493 ms | 42 ms |

The fault and maintenance lists grow in line with the amount of data, because
they show every row and look up each row's equipment and user one at a time.
The report stays fast because it counts in the database. Recorded as DEF-B04
(open): add pagination and eager loading.

## 3. Restart and failure tests (`tests/reliability/`)

Each test starts the real app with `flask run` in a separate process and a SQLite
file, then breaks it on purpose. All 5 pass (they run with the normal `pytest`).

| Test | What is done | Expected and actual result |
|---|---|---|
| `test_saved_data_survives_a_crash_and_restart` | Report a high fault, then kill the server with SIGKILL and start it again | Fault, equipment status (under maintenance) and the automatic task are all still there; the same browser session still works (fixed SECRET_KEY) |
| `test_without_a_fixed_secret_key_users_must_log_in_again_after_restart` | Same, without SECRET_KEY | Users are logged out (as documented in config.py); data is still there |
| `test_locked_database_fails_cleanly_and_recovers` | Another process holds an exclusive lock on the database while a fault is reported | After about 5 s the user gets the app's "Something went wrong" page (HTTP 500, no stack trace). Nothing was half saved: no fault, no task, status unchanged. After the lock is released the same request works without a restart. **Found DEF-B03** |
| `test_broken_database_gives_503_and_error_page_then_recovers` | A table is made unavailable while the server runs | `/health/ready` returns 503, pages show the error page, `/health` still says the process is alive; after repair everything works again without a restart |
| `test_repeated_restarts_do_not_lose_or_duplicate_data` | 3 cycles of report, crash, restart | Exactly 3 reports saved: none lost and none duplicated |

`/health/ready` was added for these tests: it checks that the database can be
read (503 if not), while `/health` only shows the process is running.
