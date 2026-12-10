"""Summarise JMeter result files (.jtl, CSV format) as Markdown tables.

Usage:
    python perf/summarise_results.py perf/results/load-10-run1.jtl [more .jtl files]

For each file: samples, average, median, 95th percentile and maximum response
time (ms), throughput (requests per second) and error rate, per request and in
total. Sub-requests from followed redirects (labels ending in -0, -1, ...) are
left out so nothing is counted twice. Response codes are listed per request,
which shows how many bookings were accepted (302) and refused (400) in the
double-booking test.
"""

import csv
import re
import sys
from collections import Counter, defaultdict

SUB_REQUEST = re.compile(r"-\d+$")


def percentile(values, percent):
    ordered = sorted(values)
    index = max(0, round(percent / 100 * len(ordered)) - 1)
    return ordered[index]


def read_samples(path):
    with open(path, newline="", encoding="utf-8") as jtl:
        return [row for row in csv.DictReader(jtl) if not SUB_REQUEST.search(row["label"])]


def stats(rows):
    times = [int(row["elapsed"]) for row in rows]
    start = min(int(row["timeStamp"]) for row in rows)
    end = max(int(row["timeStamp"]) + int(row["elapsed"]) for row in rows)
    seconds = max((end - start) / 1000, 0.001)
    errors = sum(row["success"] != "true" for row in rows)
    return {
        "samples": len(rows),
        "avg": round(sum(times) / len(times)),
        "median": percentile(times, 50),
        "p95": percentile(times, 95),
        "max": max(times),
        "throughput": round(len(rows) / seconds, 1),
        "errors": f"{100 * errors / len(rows):.1f}%",
    }


def summarise(path):
    rows = read_samples(path)
    by_label = defaultdict(list)
    for row in rows:
        by_label[row["label"]].append(row)

    print(f"\n### {path}\n")
    print("| Request | Samples | Avg (ms) | Median (ms) | 95th pct (ms) | Max (ms) "
          "| Throughput (req/s) | Errors | Response codes |")
    print("|---|---|---|---|---|---|---|---|---|")
    for label in sorted(by_label):
        group = by_label[label]
        codes = Counter(row["responseCode"] for row in group)
        code_text = ", ".join(f"{code}: {count}" for code, count in sorted(codes.items()))
        values = stats(group)
        print(f"| {label} | " + " | ".join(str(v) for v in values.values()) + f" | {code_text} |")
    total = stats(rows)
    print("| **Total** | " + " | ".join(str(v) for v in total.values()) + " | |")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for jtl_file in sys.argv[1:]:
        summarise(jtl_file)
