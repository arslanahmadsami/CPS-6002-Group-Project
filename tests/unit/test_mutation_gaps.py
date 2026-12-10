"""Tests added after the first mutation analysis run (mutmut).

The first run killed 833 of 916 mutants (90.9%). Each test below kills one
or more of the surviving mutants that showed a real gap in the test suite.
The mutant ids are listed so the reasoning can be checked with
`mutmut show <id>`. Survivors judged equivalent (no observable change) are
listed in docs/testing/member-b-coverage-mutation.md.
"""

from datetime import datetime, time, timedelta

import pytest

from app.equipment import all_locations, search_equipment, validate_equipment
from app.extensions import db
from app.faults import has_duplicate_open_fault, report_fault, validate_fault
from app.maintenance import assignable_technicians, change_task_status, overdue_tasks, validate_task
from app.models import FaultReport, User
from app.reports import build_report, report_rows
from tests.factories import TODAY, make_equipment, make_fault, make_task

DAY = timedelta(days=1)


# faults.x_has_duplicate_open_fault__mutmut_7 (title condition removed)
def test_open_fault_with_a_different_title_is_not_a_duplicate(app, users):
    item = make_equipment()
    make_fault(item, users["staff"], title="Lamp flickers")
    assert has_duplicate_open_fault(item.id, "Fan is noisy") is False


# faults.x_report_fault__mutmut_33 / _39 (severity not saved)
@pytest.mark.parametrize("severity", ["low", "high", "critical"])
def test_reported_fault_keeps_its_severity(app, users, severity):
    item = make_equipment()
    report_fault({"equipment_id": item.id, "title": "Some fault",
                  "description": "Long enough description.", "severity": severity},
                 users["staff"], on_date=TODAY)
    db.session.commit()
    assert FaultReport.query.one().severity == severity


# equipment / faults / maintenance: description label in the error message
def test_description_error_messages_name_the_field(app):
    item = make_equipment()
    _, errors = validate_equipment({"asset_tag": "ABC-123", "name": "n", "location": "l",
                                    "description": "d" * 501})
    assert errors["description"] == "Description must be at most 500 characters."
    _, errors = validate_fault({"equipment_id": item.id, "title": "Valid title",
                                "description": "short", "severity": "low"})
    assert errors["description"] == "Description must be at least 10 characters."
    _, errors = validate_task({"equipment_id": item.id, "description": "",
                               "due_date": TODAY.isoformat()}, TODAY)
    assert errors["description"] == "Description is required."


# equipment.x_validate_equipment__mutmut_142..147
def test_invalid_status_message(app):
    _, errors = validate_equipment({"asset_tag": "ABC-123", "name": "n", "location": "l",
                                    "status": "broken"})
    assert errors["status"] == "Choose a valid status."


# maintenance.x_validate_task__mutmut_110..115 and _97
@pytest.mark.parametrize("value", ["9999", "abc"])
def test_technician_error_message(app, value):
    item = make_equipment()
    _, errors = validate_task({"equipment_id": item.id, "description": "Service",
                               "due_date": TODAY.isoformat(), "technician_id": value}, TODAY)
    assert errors["technician_id"] == "Choose a technician or leave it unassigned."


# maintenance.x_validate_task__mutmut_31 ("or" changed to "and")
def test_task_for_equipment_that_does_not_exist_is_refused(app):
    make_equipment()
    _, errors = validate_task({"equipment_id": "9999", "description": "Service",
                               "due_date": TODAY.isoformat()}, TODAY)
    assert errors["equipment_id"] == "Choose the equipment to maintain."


# equipment.x_search_equipment__mutmut_33..45 (escape removed on one column)
@pytest.mark.parametrize("tag, name, location, query", [
    ("ABC-001", "Probe_set", "Lab", "_"),
    ("ABC-002", "Probe", "Lab_2", "_"),
    ("ABC-003", "Probe", "Lab", "-0"),
])
def test_wildcards_are_literal_in_every_column(app, tag, name, location, query):
    make_equipment(tag, name, location)
    make_equipment("ZZZ-999", "Other", "Elsewhere")
    results, _ = search_equipment(query)
    assert [i.asset_tag for i in results] == [tag]


def test_backslash_in_search_is_literal(app):
    make_equipment("ABC-001", "Path C:\\data", "Lab")
    make_equipment("ABC-002", "Plain", "Lab")
    results, _ = search_equipment("\\")
    assert [i.asset_tag for i in results] == ["ABC-001"]


# equipment.x_all_locations__mutmut_2 (no ordering)
def test_locations_are_unique_and_sorted(app):
    for n, location in enumerate(["Zoology", "Biology", "Zoology", "Chemistry"]):
        make_equipment(f"LOC-00{n}", location=location)
    assert all_locations() == ["Biology", "Chemistry", "Zoology"]


# maintenance.x_overdue_tasks__mutmut_1..4 (ordering)
def test_overdue_tasks_are_ordered_by_due_date_then_id(app):
    item = make_equipment()
    newer = make_task(item, TODAY - DAY)
    oldest = make_task(item, TODAY - 9 * DAY)
    same_day_first = make_task(item, TODAY - 3 * DAY)
    same_day_second = make_task(item, TODAY - 3 * DAY)
    assert overdue_tasks(TODAY) == [oldest, same_day_first, same_day_second, newer]


# maintenance.x_assignable_technicians__mutmut_1..7
def test_assignable_technicians_are_technicians_and_admins_by_name(app):
    for name, role in [("Zed", "technician"), ("Amy", "admin"), ("Bob", "staff"),
                       ("Cal", "technician")]:
        user = User(name=name, email=f"{name}@x.example", role=role)
        user.set_password("irrelevant-1")
        db.session.add(user)
    db.session.commit()
    assert [u.name for u in assignable_technicians()] == ["Amy", "Cal", "Zed"]


# maintenance.x_change_task_status__mutmut_31 / _33
def test_open_task_on_other_equipment_does_not_block_availability(app):
    item = make_equipment("AAA-001", status="under_maintenance")
    make_task(make_equipment("AAA-002", status="under_maintenance"), status="scheduled")
    task = make_task(item, status="in_progress")
    change_task_status(task, "completed")
    assert item.status == "available"


def test_closed_tasks_on_same_equipment_do_not_block_availability(app):
    item = make_equipment(status="under_maintenance")
    make_task(item, status="completed")
    make_task(item, status="cancelled")
    task = make_task(item, status="in_progress")
    change_task_status(task, "completed")
    assert item.status == "available"


# reports.x_build_report__mutmut_65..72 (completed-in-period conditions)
def at(day, hour=0, minute=0, second=0):
    return datetime.combine(day, time(hour, minute, second))


def test_completed_in_period_boundaries(app):
    item = make_equipment()
    first_day = TODAY - 6 * DAY                                   # 7-day period
    due = TODAY + 30 * DAY
    make_task(item, due, "completed", completed_at=at(first_day))  # in: exactly at start
    make_task(item, due, "completed", completed_at=at(first_day) - timedelta(seconds=1))
    make_task(item, due, "completed", completed_at=at(TODAY, 23, 59, 59))   # in
    make_task(item, due, "completed", completed_at=at(TODAY + DAY))         # out: tomorrow
    make_task(item, due, "cancelled", completed_at=at(TODAY, 12))  # not completed
    assert build_report(TODAY, 7)["completed_in_period"] == 2


# reports.x_build_report__mutmut_100..106 (rounding)
def test_availability_is_rounded_to_one_decimal(app):
    make_equipment("AAA-001", status="available")
    make_equipment("AAA-002", status="booked")
    make_equipment("AAA-003", status="out_of_service")
    assert build_report(TODAY)["availability_percent"] == 66.7


# reports.x_report_rows__mutmut_15..70 (CSV labels)
def test_csv_rows_exact_content(app):
    make_equipment()
    rows = report_rows(build_report(TODAY, 7))
    assert rows == [
        ("equipment", "Available", 1), ("equipment", "Booked", 0),
        ("equipment", "Under maintenance", 0), ("equipment", "Out of service", 0),
        ("equipment", "Total", 1), ("equipment", "Availability %", 100.0),
        ("unresolved faults", "low", 0), ("unresolved faults", "medium", 0),
        ("unresolved faults", "high", 0), ("unresolved faults", "critical", 0),
        ("unresolved faults", "Total", 0),
        ("faults", "Reported in last 7 days", 0),
        ("maintenance", "Scheduled", 0), ("maintenance", "In progress", 0),
        ("maintenance", "Completed", 0), ("maintenance", "Cancelled", 0),
        ("maintenance", "Total", 0), ("maintenance", "Overdue", 0),
        ("maintenance", "Completed on time in period", 0),
        ("maintenance", "Completed late in period", 0),
    ]
