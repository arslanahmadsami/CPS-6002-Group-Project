"""Summarise a mutmut run as Markdown: score, results per function, surviving mutants.

Run from the project folder after `mutmut run` and `mutmut export-cicd-stats`:
    python tools/mutation_summary.py [--min-score 90]

With --min-score the script exits with 1 when the score is below it (used in CI).
Score = (killed + timeout) / (total - skipped), the same as mutmut's own badge.
"""

import argparse
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

STATS_FILE = Path("mutants/mutmut-cicd-stats.json")
RESULT_LINE = re.compile(r"^\s*(\S+)__mutmut_(\d+): (\S+)")


def mutmut(*args):
    run = subprocess.run(
        [sys.executable, "-m", "mutmut", *args], capture_output=True, text=True, check=True
    )
    return run.stdout


def function_name(mangled):
    # app.auth.x_is_locked -> app/auth.py: is_locked
    module, _, name = mangled.rpartition(".")
    return f"{module.replace('.', '/')}.py: {name.removeprefix('x_')}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-score", type=float, default=None)
    options = parser.parse_args()

    stats = json.loads(STATS_FILE.read_text(encoding="utf-8"))
    tested = stats["total"] - stats["skipped"]
    score = 100 * (stats["killed"] + stats["timeout"]) / tested if tested else 0.0

    by_function = defaultdict(Counter)
    survivors = []
    for line in mutmut("results", "--all", "true").splitlines():
        match = RESULT_LINE.match(line)
        if not match:
            continue
        mangled, number, status = match.groups()
        by_function[function_name(mangled)][status] += 1
        if status != "killed":
            survivors.append((f"{mangled}__mutmut_{number}", status))

    print("# Mutation testing results\n")
    print(f"**Mutation score: {score:.1f}%** ({stats['killed']} killed of {tested} mutants)\n")
    print("| Total | Killed | Survived | Timeout | No tests | Suspicious | Skipped |")
    print("|---|---|---|---|---|---|---|")
    print(
        f"| {stats['total']} | {stats['killed']} | {stats['survived']} | {stats['timeout']} "
        f"| {stats['no_tests']} | {stats['suspicious']} | {stats['skipped']} |\n"
    )

    print("## Per function\n")
    print("| Function | Mutants | Killed | Not killed |")
    print("|---|---|---|---|")
    for name in sorted(by_function):
        counts = by_function[name]
        total = sum(counts.values())
        print(f"| {name} | {total} | {counts['killed']} | {total - counts['killed']} |")

    print(f"\n## Mutants not killed ({len(survivors)})\n")
    for name, status in survivors:
        diff = mutmut("show", name)
        lines = [line for line in diff.splitlines() if line.startswith(("-", "+"))]
        lines = [line for line in lines if not line.startswith(("---", "+++"))]
        print(f"### {name} ({status})\n")
        print("```diff")
        print("\n".join(lines))
        print("```\n")

    if options.min_score is not None:
        passed = score >= options.min_score
        result = "passed" if passed else "FAILED"
        print(f"Quality gate (at least {options.min_score:.0f}%): **{result}**")
        return 0 if passed else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
