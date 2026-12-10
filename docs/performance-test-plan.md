# Performance and concurrency test plan

**Version:** v1 (9 December 2026)
**Tool:** Apache JMeter 5.6.3 (command-line mode), app served by waitress
**Risks covered:** R-31 (pages too slow under load), R-22 (double-booking when many users book the same slot at the same moment)

## 1. Test environment

| Item | Value |
|---|---|
| Server | waitress 3.0.2 (production-style WSGI server, 4 threads by default) on `127.0.0.1:5000` |
| Database | SQLite (`instance/lab.db`), sample data from `flask --app app seed` |
| Load generator | JMeter 5.6.3 on the same computer, Java 21 |
| Computer | (Intel(R) Core(TM) Ultra 9 285H (2.90 GHz), 32.0 GB, Edition	Windows 11 Home
Version	26H2) |
| Python | (`Python 3.14.7`) |

Flask's built-in development server is not used, because it is not designed for production load and would make the results unrepresentative.

## 2. Test cases

| Test ID | Risk | Test | Users | Expected (hypothesis) |
|---|---|---|---|---|
| TC-PERF-01 | R-31 | Load test: log in once, then open Equipment status, My bookings and Book equipment in a loop (1 s think time) for 60 s | 10 | 95th percentile under 500 ms; 0% errors |
| TC-PERF-02 | R-31 | Same as TC-PERF-01 | 50 | 95th percentile under 500 ms; 0% errors |
| TC-PERF-03 | R-31 | Same as TC-PERF-01 | 100 | Response times rise because requests queue for the 4 server threads, but 95th percentile stays under 1000 ms; 0% errors |
| TC-CON-01 | R-22 | Double-booking test: all users open the booking form, wait for each other (Synchronizing Timer), then book PSU-001 tomorrow 14:00 to 15:00 at the same moment | 10 | R2.4: exactly 1 booking accepted (302), all others refused (400). **Hypothesis from code review:** the clash check and the save are separate steps, so two requests can both pass the check before either is saved, and more than one booking may be accepted |

The 500 ms and 1000 ms targets are our own choice for an internal web application used by lab staff; the brief does not set performance targets.

## 3. Method

- **One variable at a time:** only the number of users changes between TC-PERF-01, 02 and 03. Ramp-up (10 s), duration (60 s), think time (1 s), data and server settings stay the same.
- **Repeated runs:** each load level is run 3 times; the report uses the median of the 3 runs, and the spread between runs shows how stable the results are.
- **Double-booking test:** the sample data is reset before every run, so each run starts with no booking for the slot; it is run 10 times, because a race condition does not happen on every run.
- **Measured:** average, median, 95th percentile and maximum response time, throughput (requests per second) and error rate (JMeter's results, summarised by `perf/summarise_results.py`); for TC-CON-01 also the number of accepted bookings and the database count (`perf/count_bookings.py`).

## 4. How to run (Windows Command Prompt, project folder, virtual environment active)

Terminal 1, start the app under waitress:

```
python -m flask --app app seed
python -m waitress --listen=127.0.0.1:5000 --call app:create_app
```

Terminal 2, load tests (replace `PASSWORD` with the `SEED_PASSWORD` from `.env`):

```
set JMETER=C:\Users\arsla\apache-jmeter-5.6.3\bin\jmeter.bat
mkdir perf\results
for %u in (10 50 100) do for %r in (1 2 3) do call %JMETER% -n -t perf\load-test.jmx -Jusers=%u -Jrampup=10 -Jduration=60 -Jpassword=PASSWORD -l perf\results\load-%u-run%r.jtl -e -o perf\results\load-%u-run%r-report
```

Double-booking test, 10 runs, sample data reset before each:

```
for /L %r in (1,1,10) do (python -m flask --app app seed > nul & call %JMETER% -n -t perf\double-booking.jmx -Jusers=10 -Jpassword=PASSWORD -l perf\results\race-run%r.jtl & python -m perf.count_bookings >> perf\results\race-counts.txt)
```

Summaries for the report:

```
python perf\summarise_results.py perf\results\load-10-run1.jtl perf\results\load-10-run2.jtl perf\results\load-10-run3.jtl
type perf\results\race-counts.txt
```

## 5. Results

### Load tests (median of 3 runs)

| Test ID | Users | Samples | Avg (ms) | Median (ms) | 95th pct (ms) | Max (ms) | Throughput (req/s) | Errors | Hypothesis met? |
|---|---|---|---|---|---|---|---|---|---|
| TC-PERF-01 | 10 | 545 | 13 | 9 | 28 | 152 | 9.3 | 0.0% | Yes (95th pct 28 ms, 0% errors) |
| TC-PERF-02 | 50 | 2696 | 12 | 9 | 26 | 131 | 45.8 | 0.0% | Yes (95th pct 26 ms, 0% errors) |
| TC-PERF-03 | 100 | 5306 | 27 | 5 | 24 | 30002 | 90.1 | 0.1% | No (95th pct 24 ms, but about 5 requests per run timed out after 30 s) |
| TC-PERF-04 | 100 (limit 200) | 5280 | 28 | 10 | 142 | 293 | 89.6 | 0.0% | Yes (no timeouts, slowest 293 ms) |

### Double-booking test (TC-CON-01, 10 users, 10 runs)

| | Runs with more than 1 booking saved | Most bookings saved in one run | Errors (other than 400) |
|---|---|---|---|
| Before the fix | 8 of 10 | 4 | None |
| After the fix | 0 of 10 | 1 | None |

## 6. Limitations

- JMeter and the app run on the same computer, so they share the processor; results are lower than on a separate server and network delay is not included.
- SQLite and a laptop are not a production setup; the results compare load levels on this setup, they do not predict production capacity.
- Runs are short (60 s), with a small amount of data; long-running effects such as memory growth are not tested.
- One user account is used for all virtual users; real users would each have their own bookings.
