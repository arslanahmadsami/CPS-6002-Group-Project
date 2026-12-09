"""BVA and EP for booking rules (R2.2 to R2.6), TC-B-01 to TC-B-19 and TC-E-01 to TC-E-04."""

from datetime import datetime

import pytest

from app.booking import booking_errors, find_clash

# Fixed "now" so results never depend on the day the tests run
NOW = datetime(2026, 12, 9, 9, 0)


def at(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute)


@pytest.fixture
def existing_booking(users, equipment, make_booking):
    """An active booking on 10 Dec from 10:00 to 11:00."""
    item = equipment["available"]
    make_booking(item, users["staff"], at(10, 10), at(10, 11))
    return item


@pytest.mark.parametrize(
    "start, end, clash",
    [
        pytest.param(at(10, 11), at(10, 12), False, id="TC-B-01"),
        pytest.param(at(10, 9), at(10, 10), False, id="TC-B-02"),
        pytest.param(at(10, 10, 59), at(10, 12), True, id="TC-B-03"),
        pytest.param(at(10, 9), at(10, 10, 1), True, id="TC-B-04"),
        pytest.param(at(10, 10), at(10, 11), True, id="TC-B-05"),
        pytest.param(at(10, 9), at(10, 12), True, id="TC-B-06"),
        pytest.param(at(10, 10, 15), at(10, 10, 45), True, id="TC-B-07"),
    ],
)
def test_overlap_boundaries(existing_booking, start, end, clash):
    errors = booking_errors(existing_booking, start, end, now=NOW)

    if clash:
        assert len(errors) == 1
        assert "is already booked from 10:00 to 11:00" in errors[0]
    else:
        assert errors == []


@pytest.mark.parametrize(
    "start, end, expected_error",
    [
        pytest.param(at(10, 9), at(10, 17), None, id="TC-B-08"),
        pytest.param(
            at(10, 9), at(10, 17, 1), "A booking can be at most 8 hours long.", id="TC-B-09"
        ),
        pytest.param(
            at(10, 10), at(10, 10), "The end time must be after the start time.", id="TC-B-10"
        ),
        pytest.param(
            at(10, 11), at(10, 10), "The end time must be after the start time.", id="TC-B-11"
        ),
        pytest.param(
            at(9, 9), at(9, 10), "The start time must be in the future.", id="TC-B-12"
        ),
        pytest.param(at(9, 9, 1), at(9, 10), None, id="TC-B-13"),
        pytest.param(
            at(8, 9), at(8, 10), "The start time must be in the future.", id="TC-B-14"
        ),
    ],
)
def test_time_rules(equipment, start, end, expected_error):
    errors = booking_errors(equipment["available"], start, end, now=NOW)

    if expected_error is None:
        assert errors == []
    else:
        assert errors == [expected_error]


def test_tc_b_16_other_equipment_at_the_same_time_is_allowed(existing_booking, equipment):
    # R2.4 is per piece of equipment
    assert find_clash(existing_booking, at(10, 10), at(10, 11)) is not None
    assert find_clash(equipment["booked"], at(10, 10), at(10, 11)) is None


@pytest.mark.parametrize(
    "has_equipment, start, end, message",
    [
        pytest.param(False, at(10, 14), at(10, 15), "Choose a piece of equipment.", id="TC-B-17"),
        pytest.param(
            True, at(10, 14), None, "Enter a valid date, start time and end time.", id="TC-B-18"
        ),
        pytest.param(
            True, None, at(10, 15), "Enter a valid date, start time and end time.", id="TC-B-19"
        ),
    ],
)
def test_missing_values(equipment, has_equipment, start, end, message):
    item = equipment["available"] if has_equipment else None

    assert booking_errors(item, start, end, now=NOW) == [message]


def test_tc_b_15_cancelled_booking_does_not_block(users, equipment, make_booking):
    item = equipment["available"]
    make_booking(item, users["staff"], at(10, 13), at(10, 14), status="cancelled")

    assert booking_errors(item, at(10, 13), at(10, 14), now=NOW) == []


@pytest.mark.parametrize(
    "status, expected_error",
    [
        pytest.param("available", None, id="TC-E-01"),
        pytest.param("booked", None, id="TC-E-02"),
        pytest.param(
            "under_maintenance",
            "TEST-003 cannot be booked while it is under maintenance.",
            id="TC-E-03",
        ),
        pytest.param(
            "out_of_service",
            "TEST-004 cannot be booked while it is out of service.",
            id="TC-E-04",
        ),
    ],
)
def test_bookable_statuses(equipment, status, expected_error):
    errors = booking_errors(equipment[status], at(10, 14), at(10, 15), now=NOW)

    if expected_error is None:
        assert errors == []
    else:
        assert errors == [expected_error]
