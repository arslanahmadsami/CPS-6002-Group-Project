"""State transition tests for equipment status (R5.2, R5.3).

TC-S-01 to TC-S-17 and TC-S-23 to TC-S-27. TC-S-18 to TC-S-22 are page tests.
"""

import pytest

from app.models import Equipment
from app.status import change_status, is_allowed_transition, next_statuses

# All 16 pairs of statuses, expected results from R5.2
TRANSITIONS = [
    pytest.param("available", "booked", True, id="TC-S-01"),
    pytest.param("available", "under_maintenance", True, id="TC-S-02"),
    pytest.param("available", "out_of_service", True, id="TC-S-03"),
    pytest.param("booked", "available", True, id="TC-S-04"),
    pytest.param("booked", "under_maintenance", True, id="TC-S-05"),
    pytest.param("under_maintenance", "available", True, id="TC-S-06"),
    pytest.param("under_maintenance", "out_of_service", True, id="TC-S-07"),
    pytest.param("out_of_service", "under_maintenance", True, id="TC-S-08"),
    pytest.param("booked", "out_of_service", False, id="TC-S-09"),
    pytest.param("under_maintenance", "booked", False, id="TC-S-10"),
    pytest.param("out_of_service", "available", False, id="TC-S-11"),
    pytest.param("out_of_service", "booked", False, id="TC-S-12"),
    pytest.param("available", "available", False, id="TC-S-13"),
    pytest.param("booked", "booked", False, id="TC-S-14"),
    pytest.param("under_maintenance", "under_maintenance", False, id="TC-S-15"),
    pytest.param("out_of_service", "out_of_service", False, id="TC-S-16"),
]


def make_equipment(status):
    return Equipment(asset_tag="TEST-001", name="Test equipment", location="Lab", status=status)


@pytest.mark.parametrize("old, new, allowed", TRANSITIONS)
def test_transition_rule(old, new, allowed):
    assert is_allowed_transition(old, new) is allowed


@pytest.mark.parametrize("old, new, allowed", TRANSITIONS)
def test_change_status(old, new, allowed):
    item = make_equipment(old)

    error = change_status(item, new)

    if allowed:
        assert error is None
        assert item.status == new
    else:
        assert error is not None
        assert item.status == old  # refused changes leave the status alone


@pytest.mark.parametrize(
    "old, new, message",
    [
        pytest.param(
            "booked",
            "out_of_service",
            "TEST-001 cannot change from booked to out of service.",
            id="TC-S-09-message",
        ),
        pytest.param(
            "available", "available", "TEST-001 is already available.", id="TC-S-13-message"
        ),
        pytest.param(
            "out_of_service",
            "out_of_service",
            "TEST-001 is already out of service.",
            id="TC-S-16-message",
        ),
    ],
)
def test_refusal_message(old, new, message):
    assert change_status(make_equipment(old), new) == message


def test_tc_s_17_unknown_status_is_refused():
    item = make_equipment("available")

    assert change_status(item, "broken") == "'broken' is not a valid status."
    assert item.status == "available"


def test_tc_s_23_unknown_current_status_is_refused_not_crashed():
    assert is_allowed_transition("broken", "available") is False


# Options shown in the status dropdown, from R5.2
@pytest.mark.parametrize(
    "current, options",
    [
        pytest.param(
            "available", ["booked", "under_maintenance", "out_of_service"], id="TC-S-24"
        ),
        pytest.param("booked", ["available", "under_maintenance"], id="TC-S-25"),
        pytest.param("under_maintenance", ["available", "out_of_service"], id="TC-S-26"),
        pytest.param("out_of_service", ["under_maintenance"], id="TC-S-27"),
    ],
)
def test_dropdown_options(current, options):
    assert next_statuses(current) == options
