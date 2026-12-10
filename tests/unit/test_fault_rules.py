"""Q1 unit tests: fault reporting rules (R3.2 to R3.6).

Test design:
- Decision table (R3.4): conditions are severity, equipment status and
  "duplicate open fault"; actions are accept/refuse, equipment status change
  and automatic maintenance task. Every one of the 4 x 4 x 2 = 32 combinations
  is tested (rules DT-1 to DT-9 in docs/testing/member-b-test-design.md).
- EP and BVA on the form fields.
"""

from datetime import timedelta

import pytest

from app.extensions import db
from app.faults import (
    change_fault_status,
    decide_fault_outcome,
    has_duplicate_open_fault,
    report_fault,
    validate_fault,
)
from app.models import MaintenanceTask
from tests.factories import TODAY, make_equipment, make_fault

STATUSES = ["available", "booked", "under_maintenance", "out_of_service"]

# The decision table, written out in full. (severity, equipment status) ->
# (new equipment status, days until the automatic task is due).
DECISION_TABLE = {
    # DT-2: low and medium change nothing
    **{("low", s): (None, None) for s in STATUSES},
    **{("medium", s): (None, None) for s in STATUSES},
    # DT-3 to DT-5: high
    ("high", "available"): ("under_maintenance", 2),
    ("high", "booked"): ("under_maintenance", 2),
    ("high", "under_maintenance"): (None, 2),
    ("high", "out_of_service"): (None, 2),
    # DT-6 to DT-9: critical
    ("critical", "available"): ("out_of_service", 0),
    ("critical", "booked"): ("under_maintenance", 0),
    ("critical", "under_maintenance"): ("out_of_service", 0),
    ("critical", "out_of_service"): (None, 0),
}


@pytest.mark.parametrize("severity, status", sorted(DECISION_TABLE))
def test_decision_table_new_fault(severity, status):
    new_status, due_in = DECISION_TABLE[(severity, status)]
    assert decide_fault_outcome(severity, status, duplicate_open=False) == {
        "accepted": True, "new_status": new_status, "task_due_in": due_in,
    }


@pytest.mark.parametrize("severity, status", sorted(DECISION_TABLE))
def test_decision_table_duplicate_is_always_refused(severity, status):
    # DT-1: a duplicate is refused whatever the other conditions are
    assert decide_fault_outcome(severity, status, duplicate_open=True) == {
        "accepted": False, "new_status": None, "task_due_in": None,
    }


# --- report_fault applies the decision table to the database --------------

def test_high_fault_changes_status_and_creates_task(app, users):
    item = make_equipment(status="available")
    cleaned = {"equipment_id": item.id, "title": "Smoke from fan",
               "description": "Burning smell after 5 minutes.", "severity": "high"}

    fault, outcome = report_fault(cleaned, users["staff"], on_date=TODAY)
    db.session.commit()

    assert fault.status == "open"
    assert item.status == "under_maintenance"
    task = MaintenanceTask.query.one()
    assert task.due_date == TODAY + timedelta(days=2)
    assert task.status == "scheduled"
    assert task.technician is None
    assert task.description == "Investigate fault: Smoke from fan"


def test_low_fault_changes_nothing_else(app, users):
    item = make_equipment(status="booked")
    cleaned = {"equipment_id": item.id, "title": "Loose knob",
               "description": "Focus knob is a bit loose.", "severity": "low"}

    report_fault(cleaned, users["staff"], on_date=TODAY)
    db.session.commit()

    assert item.status == "booked"
    assert MaintenanceTask.query.count() == 0


def test_duplicate_report_is_not_saved(app, users):
    item = make_equipment()
    make_fault(item, users["staff"], title="Lamp flickers")
    cleaned = {"equipment_id": item.id, "title": "lamp FLICKERS",
               "description": "Same problem again today.", "severity": "critical"}

    fault, outcome = report_fault(cleaned, users["admin"], on_date=TODAY)

    assert fault is None and outcome["accepted"] is False
    assert item.status == "available"
    assert MaintenanceTask.query.count() == 0


# --- R3.3 what counts as a duplicate ----------------------------------------

@pytest.mark.parametrize("existing_status, duplicate", [
    ("open", True), ("in_progress", True), ("resolved", False),
])
def test_only_unresolved_faults_count_as_duplicates(app, users, existing_status, duplicate):
    item = make_equipment()
    make_fault(item, users["staff"], title="Lamp flickers", status=existing_status)
    assert has_duplicate_open_fault(item.id, "Lamp flickers") is duplicate


def test_same_title_on_other_equipment_is_not_a_duplicate(app, users):
    first = make_equipment("AAA-001")
    second = make_equipment("AAA-002")
    make_fault(first, users["staff"], title="Lamp flickers")
    assert has_duplicate_open_fault(second.id, "Lamp flickers") is False


# --- R3.2 form validation (EP and BVA) --------------------------------------

def fault_form(item_id, **changes):
    data = {"equipment_id": str(item_id), "title": "Lamp flickers",
            "description": "Flickers after ten minutes.", "severity": "medium"}
    data.update(changes)
    return data


def test_valid_fault_form(app):
    item = make_equipment()
    cleaned, errors = validate_fault(fault_form(item.id))
    assert errors == {}
    assert cleaned["equipment_id"] == item.id


@pytest.mark.parametrize("length, valid", [
    (0, False), (4, False), (5, True), (6, True), (119, True), (120, True), (121, False),
])
def test_title_length_boundaries(app, length, valid):
    item = make_equipment()
    _, errors = validate_fault(fault_form(item.id, title="t" * length))
    assert ("title" not in errors) is valid


@pytest.mark.parametrize("length, valid", [
    (0, False), (9, False), (10, True), (11, True), (999, True), (1000, True), (1001, False),
])
def test_description_length_boundaries(app, length, valid):
    item = make_equipment()
    _, errors = validate_fault(fault_form(item.id, description="d" * length))
    assert ("description" not in errors) is valid


def test_title_length_is_counted_after_trimming(app):
    item = make_equipment()
    _, errors = validate_fault(fault_form(item.id, title="  abcd  "))
    assert errors["title"] == "Title must be at least 5 characters."


def test_title_too_long_message(app):
    item = make_equipment()
    _, errors = validate_fault(fault_form(item.id, title="t" * 121))
    assert errors["title"] == "Title must be at most 120 characters."


@pytest.mark.parametrize("severity", ["low", "medium", "high", "critical"])
def test_valid_severities(app, severity):
    item = make_equipment()
    _, errors = validate_fault(fault_form(item.id, severity=severity))
    assert "severity" not in errors


@pytest.mark.parametrize("severity", ["", "urgent", "HIGH"])
def test_invalid_severities(app, severity):
    item = make_equipment()
    _, errors = validate_fault(fault_form(item.id, severity=severity))
    assert errors["severity"] == "Choose a severity."


@pytest.mark.parametrize("equipment_id", ["", "abc", "9999", "-1", "1.5"])
def test_equipment_must_exist(app, equipment_id):
    make_equipment()
    _, errors = validate_fault(fault_form(equipment_id, equipment_id=equipment_id))
    assert errors["equipment_id"] == "Choose the equipment that has the fault."


# --- R3.6 fault status changes ----------------------------------------------

@pytest.mark.parametrize("current, new, allowed", [
    ("open", "in_progress", True),
    ("open", "resolved", True),
    ("in_progress", "resolved", True),
    ("open", "open", False),
    ("in_progress", "open", False),
    ("in_progress", "in_progress", False),
    ("resolved", "open", False),
    ("resolved", "in_progress", False),
    ("resolved", "resolved", False),
])
def test_fault_status_transitions(app, users, current, new, allowed):
    fault = make_fault(make_equipment(), users["staff"], status=current)
    error = change_fault_status(fault, new)
    assert (error is None) is allowed
    assert fault.status == (new if allowed else current)


def test_resolving_records_the_time(app, users):
    fault = make_fault(make_equipment(), users["staff"])
    assert fault.resolved_at is None
    change_fault_status(fault, "resolved")
    assert fault.resolved_at is not None


def test_moving_to_in_progress_does_not_set_resolved_time(app, users):
    fault = make_fault(make_equipment(), users["staff"])
    change_fault_status(fault, "in_progress")
    assert fault.resolved_at is None


def test_unknown_fault_status_is_refused(app, users):
    fault = make_fault(make_equipment(), users["staff"])
    assert change_fault_status(fault, "closed") == "'closed' is not a valid fault status."
