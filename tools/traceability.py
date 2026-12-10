"""Fill in the Result columns from a pytest run and write the traceability matrix.

Run from the project folder:
    python -m pytest --junitxml=reports/junit.xml
    python tools/traceability.py

1. Reads the pytest results (reports/junit.xml). Each test is matched to its test
   case ID through its name, e.g. test_tc_u_17_... or [TC-R-01].
2. Fills the "Result" (and "After fix") column of every test case table.
3. Writes docs/traceability-matrix.md: requirement -> risk -> test cases -> result,
   plus the E2E features and the GitHub issue for each risk.
"""

import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date
from pathlib import Path

JUNIT = Path("reports/junit.xml")
TEST_CASE_FILES = [
    Path("docs/test-cases/arslan-test-cases.md"),
    Path("docs/test-cases/shared-test-cases.md"),
]
RISK_REGISTER = Path("docs/risk-register.md")
SCENARIOS = Path("docs/test-cases/arslan-scenarios.md")
MATRIX = Path("docs/traceability-matrix.md")

# Test cases that are checked by another test case's test
COVERED_BY = {"TC-SEC-03": "TC-S-18"}

TEST_ID = re.compile(r"tc[-_]([a-z]+)[-_](\d+)", re.IGNORECASE)
RESULT_COLUMNS = ("Result", "After fix")
RANGE = re.compile(r"R(\d+)\.(\d+) to R\1\.(\d+)")
REQUIREMENT = re.compile(r"R\d+(?:\.\d+)?")


def normalise(prefix, number):
    return f"TC-{prefix.upper()}-{int(number):02d}"


def read_pytest_results():
    results = defaultdict(list)
    for case in ET.parse(JUNIT).getroot().iter("testcase"):
        if case.find("failure") is not None or case.find("error") is not None:
            outcome = "Fail"
        elif case.find("skipped") is not None:
            skipped = case.find("skipped")
            outcome = "Expected fail (xfail)" if "xfail" in skipped.get("type", "") else "Skipped"
        else:
            outcome = "Pass"
        for prefix, number in TEST_ID.findall(case.get("name", "")):
            results[normalise(prefix, number)].append(outcome)
    return results


def result_for(test_id, results):
    if test_id in COVERED_BY:
        other = result_for(COVERED_BY[test_id], results)
        return f"{other} (as {COVERED_BY[test_id]})"
    outcomes = results.get(test_id)
    if not outcomes:
        return "Not run"
    for outcome in ("Fail", "Skipped", "Expected fail (xfail)"):
        if outcome in outcomes:
            return outcome
    return "Pass"


def requirement_ids(text):
    # "R2.2 to R2.4, R2.6" -> R2.2, R2.3, R2.4, R2.6
    ids = []
    for area, first, last in RANGE.findall(text):
        ids += [f"R{area}.{n}" for n in range(int(first), int(last) + 1)]
    return ids + REQUIREMENT.findall(RANGE.sub("", text))


def join_row(cells):
    return "|" + "|".join(f" {cell} " if cell else " " for cell in cells) + "|"


def split_row(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def fill_results(path, results, rows):
    lines = path.read_text(encoding="utf-8").splitlines()
    header = None
    for i, line in enumerate(lines):
        if line.startswith("| Test ID |"):
            header = split_row(line)
            continue
        if not line.startswith("|"):
            header = None
            continue
        cells = split_row(line)
        if header is None or not TEST_ID.match(cells[0]):
            continue
        if len(cells) != len(header):
            print(f"Skipped {cells[0]} in {path.name}: wrong number of cells")
            continue
        test_id = normalise(*TEST_ID.match(cells[0]).groups())
        result = result_for(test_id, results)
        for column in RESULT_COLUMNS:
            if column in header:
                cells[header.index(column)] = result
        lines[i] = join_row(cells)
        risks = cells[header.index("Risk")] if "Risk" in header else ""
        rows.append((test_id, re.findall(r"R-\d+", risks), result, path.name))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_risks():
    risks = []
    header = None
    for line in RISK_REGISTER.read_text(encoding="utf-8").splitlines():
        if line.startswith("| ID |"):
            header = split_row(line)
            continue
        if header is None or not line.startswith("| R-"):
            continue
        row = dict(zip(header, split_row(line), strict=False))
        risks.append(
            {
                "id": row["ID"],
                "risk": row.get("Risk (what could go wrong)", row.get("Risk", "")),
                "requirements": requirement_ids(row.get("Requirement", "")),
                "issue": row.get("Issue", ""),
                "status": row.get("Status", ""),
            }
        )
    return risks


def read_features():
    features = []
    text = SCENARIOS.read_text(encoding="utf-8")
    for match in re.finditer(r"^## Feature: (.+?) \((R[^)]*)\)", text, re.MULTILINE):
        features.append((match.group(1), requirement_ids(match.group(2))))
    return features


def covers(feature_requirements, requirement):
    return any(
        r == requirement or r.startswith(requirement + ".") or requirement.startswith(r + ".")
        for r in feature_requirements
    )


def compress(test_ids):
    # TC-B-01, TC-B-02, TC-B-03 -> TC-B-01 to TC-B-03
    groups = []
    for test_id in test_ids:
        prefix, _, number = test_id.rpartition("-")
        last = groups[-1] if groups else None
        if last and last[0] == prefix and int(number) == last[2] + 1:
            last[2] = int(number)
        else:
            groups.append([prefix, int(number), int(number)])
    parts = []
    for prefix, first, last in groups:
        if first == last:
            parts.append(f"{prefix}-{first:02d}")
        elif last == first + 1:
            parts += [f"{prefix}-{first:02d}", f"{prefix}-{last:02d}"]
        else:
            parts.append(f"{prefix}-{first:02d} to {prefix}-{last:02d}")
    return ", ".join(parts)


def summary(results):
    counts = defaultdict(int)
    for result in results:
        counts[result.split(" (")[0]] += 1
    return ", ".join(f"{n} {name}" for name, n in sorted(counts.items())) or "No test cases"


def write_matrix(rows, risks, features):
    tests_by_risk = defaultdict(list)
    for test_id, risk_ids, result, _ in rows:
        for risk_id in risk_ids:
            tests_by_risk[risk_id].append((test_id, result))

    out = [
        "# Traceability matrix",
        "",
        f"Generated by `tools/traceability.py` from the pytest run on {date.today():%d %B %Y}.",
        "Each test case is linked to a risk (Risk column of the test case files), and each risk",
        "to its requirements (`docs/risk-register.md`). E2E features come from",
        "`docs/test-cases/arslan-scenarios.md`.",
        "",
        "| Requirement | Risk | Test cases | pytest result | E2E features | Issue | Risk status |",
        "|---|---|---|---|---|---|---|",
    ]
    for risk in sorted(risks, key=lambda r: (r["requirements"] or ["R9"])[0]):
        tests = tests_by_risk.get(risk["id"], [])
        ids = compress(test_id for test_id, _ in tests) or "None (see the risk register)"
        e2e = [
            name for name, reqs in features if any(covers(reqs, r) for r in risk["requirements"])
        ]
        out.append(
            f"| {', '.join(risk['requirements'])} | {risk['id']}: {risk['risk']} | {ids} "
            f"| {summary(result for _, result in tests)} | {'; '.join(e2e) or '-'} "
            f"| {risk['issue'] or '-'} | {risk['status']} |"
        )

    unlinked = [test_id for test_id, risk_ids, _, _ in rows if not risk_ids]
    total = summary(result for _, _, result, _ in rows)
    out += [
        "",
        f"**Test cases in the test case files:** {len(rows)} ({total}).",
        f"**Test cases not linked to a risk:** {', '.join(unlinked) or 'none'}.",
        "",
    ]
    MATRIX.write_text("\n".join(out), encoding="utf-8")


def main():
    if not JUNIT.exists():
        print("Run first: python -m pytest --junitxml=reports/junit.xml")
        return 1
    results = read_pytest_results()
    rows = []
    for path in TEST_CASE_FILES:
        fill_results(path, results, rows)
    write_matrix(rows, read_risks(), read_features())

    not_run = [test_id for test_id, _, result, _ in rows if result == "Not run"]
    failed = [test_id for test_id, _, result, _ in rows if result.startswith("Fail")]
    print(f"{len(rows)} test cases updated; matrix written to {MATRIX}")
    print(f"Not run: {', '.join(not_run) or 'none'}")
    print(f"Failed: {', '.join(failed) or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
