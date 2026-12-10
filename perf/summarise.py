"""Turn Locust's *_stats.csv files into one Markdown table (used by run_experiments.sh)."""

import csv
import sys
from pathlib import Path

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/perf")
print("| Users | Requests | Failures | Error % | Req/s | Median ms | p95 ms | p99 ms | Max ms |")
print("|---|---|---|---|---|---|---|---|---|")
for path in sorted(folder.glob("u*_stats.csv"), key=lambda p: int(p.stem[1:].split("_")[0])):
    users = int(path.stem[1:].split("_")[0])
    rows = {row["Name"]: row for row in csv.DictReader(path.open())}
    total = rows["Aggregated"]
    requests = int(total["Request Count"])
    failures = int(total["Failure Count"])
    print(f"| {users} | {requests} | {failures} | {100 * failures / max(requests, 1):.2f} | "
          f"{float(total['Requests/s']):.1f} | {total['50%']} | {total['95%']} | "
          f"{total['99%']} | {float(total['Max Response Time']):.0f} |")

print()
print("Slowest endpoints at the highest load (p95):")
print()
path = max(folder.glob("u*_stats.csv"), key=lambda p: int(p.stem[1:].split("_")[0]))
rows = [r for r in csv.DictReader(path.open()) if r["Name"] != "Aggregated"]
for row in sorted(rows, key=lambda r: -float(r["95%"]))[:5]:
    print(f"- {row['Type']} {row['Name']}: p95 {row['95%']} ms, median {row['50%']} ms, "
          f"{row['Request Count']} requests, {row['Failure Count']} failures")
