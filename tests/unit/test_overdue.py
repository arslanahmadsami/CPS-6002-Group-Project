"""Q1 unit tests: maintenance scheduling and overdue calculation (R4.2 to R4.7).

Test design: date boundary values around "today" (yesterday / today /
tomorrow; today + 365 / + 366), month, year and leap-year boundaries, and
EP on the task status (open vs. closed). See tables MT-1 to MT-4 in
docs/testing/member-b-test-design.md. A fixed TODAY is used so the
tests give the same result on any day.
"""

from datetime import date, timedelta

import pytest

from app.maintenance import (
    change_task_status,
    days_overdue,
    is_overdue,
    overdue_tasks,
    validate_task,
)
from app.models import MaintenanceTask
from app.validation import parse_date
from tests.factories import TODAY, make_equipment, make_task

DAY = timedelta(days=1)


# --- MT-1 overdue: date boundaries -------------------------------------------

@pytest.mark.parametrize("due, overdue, days", [
    (TODAY - 30 * DAY, True, 30),
    (TODAY - 2 * DAY, True, 2),
    (TODAY - DAY, True, 1),      # yesterday: first overdue day
    (TODAY, False, 0),           # due today: not overdue yet
    (TODAY + DAY, False, 0),     # tomorrow
])
def test_overdue_date_boundaries(due, overdue, days):
    task = MaintenanceTask(due_date=due, status="scheduled")
    assert is_overdue(task, TODAY) is overdue
    assert days_overdue(task, TODAY) == days


@pytest.mark.parametrize("due, on, days", [
    (date(2026, 11, 30), date(2026, 12, 1), 1),   # month boundary
    (date(2026, 12, 31), date(2027, 1, 1), 1),    # year boundary
    (date(2028, 2, 28), date(2028, 3, 1), 2),     # leap year: 29 Feb exists
    (date(2027, 2, 28), date(2027, 3, 1), 1),     # not a leap year
])
def test_days_overdue_across_calendar_boundaries(due, on, days):
    task = MaintenanceTask(due_date=due, status="in_progress")
    assert days_overdue(task, on) == days


# --- MT-2 overdue: task status partitions ------------------------------------

@pytest.mark.parametrize("status, overdue", [
    ("scheduled", True), ("in_progress", True), ("completed", False), ("cancelled", False),
])
def test_only_open_tasks_can_be_overdue(status, overdue):
    task = MaintenanceTask(due_date=TODAY - 5 * DAY, status=status)
    assert is_overdue(task, TODAY) is overdue
    assert days_overdue(task, TODAY) == (5 if overdue else 0)


def test_overdue_tasks_query_matches_the_rule(app):
    item = make_equipment()
    late2 = make_task(item, TODAY - 2 * DAY)
    late1 = make_task(item, TODAY - DAY, status="in_progress")
    make_task(item, TODAY)                                  # due today
    make_task(item, TODAY + DAY)                            # future
    make_task(item, TODAY - 9 * DAY, status="completed")
    make_task(item, TODAY - 9 * DAY, status="cancelled")

    assert overdue_tasks(TODAY) == [late2, late1]           # most overdue first


# --- MT-3 schedule form: due date boundaries and formats ---------------------

def task_form(item_id, **changes):
    data = {"equipment_id": str(item_id), "description": "Annual service",
            "due_date": TODAY.isoformat(), "technician_id": ""}
    data.update(changes)
    return data


@pytest.mark.parametrize("offset, valid", [
    (-365, False), (-1, False),   # past
    (0, True), (1, True),         # today is the lower boundary
    (364, True), (365, True),     # upper boundary
    (366, False),                 # just above
])
def test_due_date_boundaries(app, offset, valid):
    item = make_equipment()
    due = (TODAY + timedelta(days=offset)).isoformat()
    cleaned, errors = validate_task(task_form(item.id, due_date=due), TODAY)
    assert ("due_date" not in errors) is valid
    if valid:
        assert cleaned["due_date"] == TODAY + timedelta(days=offset)


def test_past_due_date_message(app):
    item = make_equipment()
    _, errors = validate_task(
        task_form(item.id, due_date=(TODAY - DAY).isoformat()), TODAY
    )
    assert errors["due_date"] == "The due date cannot be in the past."


def test_due_date_too_far_ahead_message(app):
    item = make_equipment()
    _, errors = validate_task(
        task_form(item.id, due_date=(TODAY + 366 * DAY).isoformat()), TODAY
    )
    assert errors["due_date"] == "The due date must be within 365 days."


@pytest.mark.parametrize("value", [
    "", "tomorrow", "08/12/2026", "2026-13-01", "2026-12-32",
    "2027-02-29",   # 2027 is not a leap year
])
def test_due_date_must_be_a_real_iso_date(app, value):
    item = make_equipment()
    _, errors = validate_task(task_form(item.id, due_date=value), TODAY)
    assert errors["due_date"] == "Enter the due date as YYYY-MM-DD."


def test_leap_day_is_a_real_date():
    assert parse_date("2028-02-29") == date(2028, 2, 29)
    assert parse_date("2027-02-29") is None


@pytest.mark.parametrize("length, valid", [
    (0, False), (4, False), (5, True), (6, True), (199, True), (200, True), (201, False),
])
def test_task_description_length_boundaries(app, length, valid):
    item = make_equipment()
    _, errors = validate_task(task_form(item.id, description="x" * length), TODAY)
    assert ("description" not in errors) is valid


# --- MT-4 technician: optional, must be technician or admin ------------------

@pytest.mark.parametrize("role, valid", [("technician", True), ("admin", True), ("staff", False)])
def test_technician_role_partitions(app, users, role, valid):
    item = make_equipment()
    cleaned, errors = validate_task(
        task_form(item.id, technician_id=str(users[role].id)), TODAY
    )
    assert ("technician_id" not in errors) is valid
    assert cleaned["technician_id"] == (users[role].id if valid else None)


@pytest.mark.parametrize("value", ["9999", "abc"])
def test_unknown_technician_is_refused(app, value):
    item = make_equipment()
    _, errors = validate_task(task_form(item.id, technician_id=value), TODAY)
    assert "technician_id" in errors


def test_technician_is_optional(app):
    item = make_equipment()
    cleaned, errors = validate_task(task_form(item.id), TODAY)
    assert errors == {}
    assert cleaned["technician_id"] is None


def test_equipment_is_required(app):
    _, errors = validate_task(task_form(""), TODAY)
    assert errors["equipment_id"] == "Choose the equipment to maintain."


# --- R4.6 / R4.7 task status changes and equipment status --------------------

@pytest.mark.parametrize("current, new, allowed", [
    ("scheduled", "in_progress", True),
    ("scheduled", "completed", True),
    ("scheduled", "cancelled", True),
    ("in_progress", "completed", True),
    ("in_progress", "cancelled", True),
    ("scheduled", "scheduled", False),
    ("in_progress", "scheduled", False),
    ("completed", "in_progress", False),
    ("completed", "cancelled", False),
    ("cancelled", "scheduled", False),
    ("cancelled", "completed", False),
])
def test_task_status_transitions(app, current, new, allowed):
    task = make_task(make_equipment(status="under_maintenance"), status=current)
    error = change_task_status(task, new)
    assert (error is None) is allowed
    assert task.status == (new if allowed else current)


def test_unknown_task_status_is_refused(app):
    task = make_task(make_equipment())
    assert change_task_status(task, "done") == "'done' is not a valid task status."


@pytest.mark.parametrize("start, after", [
    ("available", "under_maintenance"),
    ("booked", "under_maintenance"),
    ("under_maintenance", "under_maintenance"),
    ("out_of_service", "out_of_service"),
])
def test_starting_a_task_takes_equipment_out_of_use(app, start, after):
    item = make_equipment(status=start)
    task = make_task(item)
    change_task_status(task, "in_progress")
    assert item.status == after


def test_completing_the_last_open_task_makes_equipment_available(app):
    item = make_equipment(status="under_maintenance")
    task = make_task(item, status="in_progress")
    change_task_status(task, "completed")
    assert item.status == "available"
    assert task.completed_at is not None


def test_completing_one_of_two_open_tasks_keeps_equipment_under_maintenance(app):
    item = make_equipment(status="under_maintenance")
    first = make_task(item, status="in_progress")
    make_task(item, status="scheduled")
    change_task_status(first, "completed")
    assert item.status == "under_maintenance"


def test_completing_a_task_on_out_of_service_equipment_keeps_it_out_of_service(app):
    item = make_equipment(status="out_of_service")
    task = make_task(item)
    change_task_status(task, "completed")
    assert item.status == "out_of_service"


def test_cancelling_a_task_does_not_change_equipment(app):
    item = make_equipment(status="under_maintenance")
    task = make_task(item, status="in_progress")
    change_task_status(task, "cancelled")
    assert item.status == "under_maintenance"
    assert task.completed_at is None
