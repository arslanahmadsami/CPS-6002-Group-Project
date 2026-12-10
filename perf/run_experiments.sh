#!/usr/bin/env bash
# Runs the load experiments one after another against a freshly seeded app.
# Usage: SEED_PASSWORD=... perf/run_experiments.sh [seconds-per-run]
# Results: reports/perf/u<users>_stats.csv, ..._failures.csv and a summary.
set -euo pipefail
DURATION="${1:-60}"
PORT=5099
mkdir -p reports/perf
export DATABASE_URL="sqlite:///perf.db" FLASK_SKIP_DOTENV=1 SECRET_KEY=perf-run-key
: "${SEED_PASSWORD:?Set SEED_PASSWORD}"

for USERS in ${USER_LEVELS:-10 25 50 100 200 400}; do
  flask --app app seed > /dev/null            # same starting data for every run
  flask --app app run --port "$PORT" > "reports/perf/server_u${USERS}.log" 2>&1 &
  SERVER=$!
  sleep 2
  locust -f perf/locustfile.py --host "http://127.0.0.1:$PORT" --headless \
    -u "$USERS" -r "$(( USERS / 5 > 10 ? USERS / 5 : 10 ))" -t "${DURATION}s" --csv "reports/perf/u${USERS}" \
    --only-summary > "reports/perf/locust_u${USERS}.txt" 2>&1 || true
  kill "$SERVER"; wait "$SERVER" 2>/dev/null || true
done
python perf/summarise.py reports/perf > reports/perf/summary.md
cat reports/perf/summary.md
