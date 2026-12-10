"""Booking pages (R2.1, R2.4 to R2.8), TC-E-05 and TC-G-01 to TC-G-10."""

from datetime import date, datetime, time, timedelta

import pytest

from app import booking as booking_module
from app.extensions import db
from app.models import Booking

TOMORROW = date.today() + timedelta(days=1)


def tomorrow_at(hour, minute=0):
    return datetime.combine(TOMORROW, time(hour, minute))


def booking_form(item, start="10:00", end="11:00", purpose="Lab session", day=None):
    return {
        "equipment_id": str(item.id) if item is not None else "",
        "date": day or TOMORROW.isoformat(),
        "start_time": start,
        "end_time": end,
        "purpose": purpose,
    }


def status_of(booking):
    return db.session.get(Booking, booking.id).status


def test_tc_e_05_only_bookable_equipment_is_offered(client, users, equipment, login):
    login("staff@test.example")

    response = client.get("/bookings/new")

    assert b"TEST-001" in response.data  # available
    assert b"TEST-002" in response.data  # booked
    assert b"TEST-003" not in response.data  # under maintenance
    assert b"TEST-004" not in response.data  # out of service


def test_tc_g_01_staff_books_equipment(client, users, equipment, login):
    login("staff@test.example")

    response = client.post(
        "/bookings/new", data=booking_form(equipment["available"]), follow_redirects=True
    )

    assert b"Booked TEST-001" in response.data
    assert Booking.query.count() == 1


def test_tc_g_02_overlapping_booking_is_refused(client, users, equipment, login, make_booking):
    item = equipment["available"]
    make_booking(item, users["technician"], tomorrow_at(10), tomorrow_at(11))
    login("staff@test.example")

    response = client.post("/bookings/new", data=booking_form(item, "10:30", "11:30"))

    assert response.status_code == 400
    assert b"already booked" in response.data
    assert Booking.query.count() == 1


@pytest.mark.parametrize(
    "length, expected_status",
    [
        pytest.param(200, 302, id="TC-G-03"),
        pytest.param(201, 400, id="TC-G-04"),
    ],
)
def test_purpose_length(client, users, equipment, login, length, expected_status):
    login("staff@test.example")

    response = client.post(
        "/bookings/new", data=booking_form(equipment["available"], purpose="x" * length)
    )

    assert response.status_code == expected_status
    if expected_status == 400:
        assert b"The purpose must be at most 200 characters." in response.data


def test_tc_g_05_invalid_date_is_refused(client, users, equipment, login):
    login("staff@test.example")

    response = client.post(
        "/bookings/new", data=booking_form(equipment["available"], day="2026-13-01")
    )

    assert response.status_code == 400
    assert b"Enter a valid date, start time and end time." in response.data


def test_tc_g_06_invalid_equipment_is_refused(client, users, login):
    login("staff@test.example")
    form = booking_form(None)
    form["equipment_id"] = "abc"

    response = client.post("/bookings/new", data=form)

    assert response.status_code == 400
    assert b"Choose a piece of equipment." in response.data


def test_tc_g_07_staff_cancels_own_booking(client, users, equipment, login, make_booking):
    booking = make_booking(
        equipment["available"], users["staff"], tomorrow_at(10), tomorrow_at(11)
    )
    login("staff@test.example")

    response = client.post(f"/bookings/{booking.id}/cancel", follow_redirects=True)

    assert b"Booking for TEST-001 cancelled." in response.data
    assert status_of(booking) == "cancelled"


def test_tc_g_08_cancelling_twice(client, users, equipment, login, make_booking):
    booking = make_booking(
        equipment["available"],
        users["staff"],
        tomorrow_at(10),
        tomorrow_at(11),
        status="cancelled",
    )
    login("staff@test.example")

    response = client.post(f"/bookings/{booking.id}/cancel", follow_redirects=True)

    assert b"This booking is already cancelled." in response.data


def test_tc_g_09_admin_cancels_another_users_booking(
    client, users, equipment, login, make_booking
):
    booking = make_booking(
        equipment["available"], users["staff"], tomorrow_at(10), tomorrow_at(11)
    )
    login("admin@test.example")

    client.post(f"/bookings/{booking.id}/cancel")

    assert status_of(booking) == "cancelled"


# Regression test for the double-booking race found by the concurrency test (R2.4)
def test_tc_g_10_clash_check_and_save_run_under_the_booking_lock(
    client, users, equipment, login, monkeypatch
):
    lock_held = []
    real_check = booking_module.booking_errors

    def check_and_note_lock(*args, **kwargs):
        lock_held.append(booking_module.BOOKING_LOCK.locked())
        return real_check(*args, **kwargs)

    monkeypatch.setattr(booking_module, "booking_errors", check_and_note_lock)
    login("staff@test.example")

    client.post("/bookings/new", data=booking_form(equipment["available"]))

    assert lock_held == [True]
    assert Booking.query.count() == 1
