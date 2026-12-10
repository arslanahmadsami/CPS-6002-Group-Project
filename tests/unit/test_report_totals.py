"""Q1 unit tests: report figures and totals (R7.2 to R7.6).

Test design: each total must equal the sum of its rows (R7.6); BVA on the
reporting period (0, 1, 365, 366) and on the period's start and end times;
on-time vs late completion boundary (completed on the due date / the day after).
"""

from datetime import datetime, time, timedelta

import pytest

from app.reports import build_report, report_rows, validate_period
from tests.factories import TODAY, make_equipment, make_fault, make_task

DAY = timedelta(days=1)


def at(day, hour=12, minute=0, second=0):
    return datetime.combine(day, time(hour, minute, second))


@pytest.fixture
def sample(app, users):
    """A small, known data set: 5 items, 4 faults, 6 tasks."""
    a = make_equipment("AAA-001", status="available")
    b = make_equipment("AAA-002", status="available")
    c = make_equipment("AAA-003", status="booked")
    d = make_equipment("AAA-004", status="under_maintenance")
    make_equipment("AAA-005", status="out_of_service")

    staff = users["staff"]
    make_fault(a, staff, "Fault one", "low", "open", at(TODAY))
    make_fault(b, staff, "Fault two", "high", "in_progress", at(TODAY - 5 * DAY))
    make_fault(c, staff, "Fault three", "high", "open", at(TODAY - 40 * DAY))
    make_fault(d, staff, "Fault four", "critical", "resolved", at(TODAY - 2 * DAY))

    make_task(a, TODAY - 3 * DAY)                                       # overdue 3
    make_task(b, TODAY - DAY, status="in_progress")                     # overdue 1
    make_task(c, TODAY)                                                 # due today
    make_task(d, TODAY - 10 * DAY, status="completed",
              completed_at=at(TODAY - 10 * DAY, 17))                    # on time
    make_task(d, TODAY - 10 * DAY, status="completed",
              completed_at=at(TODAY - 9 * DAY, 9))                      # late
    make_task(a, TODAY - 50 * DAY, status="cancelled")


def test_equipment_counts_and_total(sample):
    report = build_report(TODAY)
    assert report["equipment_by_status"] == {
        "available": 2, "booked": 1, "under_maintenance": 1, "out_of_service": 1,
    }
    assert report["equipment_total"] == 5
    assert report["availability_percent"] == 60.0   # (2 available + 1 booked) / 5


def test_unresolved_faults_by_severity_and_total(sample):
    report = build_report(TODAY)
    assert report["unresolved_by_severity"] == {"low": 1, "medium": 0, "high": 2, "critical": 0}
    assert report["unresolved_total"] == 3
    assert report["faults_total"] == 4


def test_task_counts_overdue_and_completion(sample):
    report = build_report(TODAY)
    assert report["tasks_by_status"] == {
        "scheduled": 2, "in_progress": 1, "completed": 2, "cancelled": 1,
    }
    assert report["tasks_total"] == 6
    assert report["open_tasks"] == 3
    assert report["overdue_total"] == 2
    assert [days for _, days in report["overdue_tasks"]] == [3, 1]
    assert report["completed_in_period"] == 2
    assert report["completed_on_time"] == 1
    assert report["completed_late"] == 1


def test_every_total_is_the_sum_of_its_rows(sample):
    report = build_report(TODAY)
    assert report["equipment_total"] == sum(report["equipment_by_status"].values())
    assert report["unresolved_total"] == sum(report["unresolved_by_severity"].values())
    assert report["faults_total"] == sum(report["faults_by_status"].values())
    assert report["tasks_total"] == sum(report["tasks_by_status"].values())
    assert report["completed_in_period"] == (
        report["completed_on_time"] + report["completed_late"]
    )


def test_empty_database_gives_zeros_not_errors(app):
    report = build_report(TODAY)
    assert report["equipment_total"] == 0
    assert report["availability_percent"] == 0.0
    assert set(report["equipment_by_status"].values()) == {0}
    assert set(report["unresolved_by_severity"].values()) == {0}
    assert report["overdue_total"] == 0


# --- period boundaries (R7.3, R7.4) ------------------------------------------

@pytest.mark.parametrize("period, expected", [
    (1, 1),      # only today's fault
    (2, 1),      # TODAY - 1 and TODAY: still only today's fault
    (3, 2),      # starts at TODAY - 2: includes that fault
    (5, 2),      # starts at TODAY - 4: the TODAY - 5 fault is just outside
    (6, 3),      # starts at TODAY - 5: now included
    (40, 3),     # TODAY - 40 is just outside a 40-day period
    (41, 4),
    (365, 4),
])
def test_faults_in_period_boundaries(sample, period, expected):
    assert build_report(TODAY, period)["faults_in_period"] == expected


def test_period_start_is_midnight_of_first_day(app, users):
    item = make_equipment()
    first_day = TODAY - 6 * DAY      # first day of a 7-day period
    make_fault(item, users["staff"], "Exactly at start", created_at=at(first_day, 0, 0, 0))
    make_fault(item, users["staff"], "One second before",
               created_at=at(first_day, 0, 0, 0) - timedelta(seconds=1))
    make_fault(item, users["staff"], "Last second today", created_at=at(TODAY, 23, 59, 59))
    make_fault(item, users["staff"], "Tomorrow", created_at=at(TODAY + DAY, 0, 0, 0))
    assert build_report(TODAY, 7)["faults_in_period"] == 2


@pytest.mark.parametrize("completed_day_offset, on_time", [
    (-1, True),   # day before the due date
    (0, True),    # on the due date (late in the evening)
    (1, False),   # day after the due date
])
def test_on_time_boundary(app, completed_day_offset, on_time):
    due = TODAY - 3 * DAY
    make_task(make_equipment(), due, status="completed",
              completed_at=at(due + completed_day_offset * DAY, 23, 59))
    report = build_report(TODAY)
    assert report["completed_on_time"] == (1 if on_time else 0)
    assert report["completed_late"] == (0 if on_time else 1)


@pytest.mark.parametrize("value, days, has_error", [
    (None, 30, False), ("", 30, False),          # default
    ("1", 1, False), ("2", 2, False),            # lower boundary
    ("364", 364, False), ("365", 365, False),    # upper boundary
    ("0", 30, True), ("366", 30, True),          # just outside
    ("-1", 30, True), ("abc", 30, True), ("1.5", 30, True),
    (" 7 ", 7, False),
])
def test_validate_period(value, days, has_error):
    result, error = validate_period(value)
    assert result == days
    assert (error is not None) is has_error


def test_csv_rows_match_the_report(sample):
    report = build_report(TODAY)
    rows = {(section, item): value for section, item, value in report_rows(report)}
    assert rows[("equipment", "Total")] == 5
    assert rows[("equipment", "Available")] == 2
    assert rows[("unresolved faults", "Total")] == 3
    assert rows[("maintenance", "Overdue")] == 2
    assert rows[("maintenance", "Completed late in period")] == 1
    assert rows[("faults", "Reported in last 30 days")] == 3
