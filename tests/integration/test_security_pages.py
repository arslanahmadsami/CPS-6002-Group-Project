"""Security tests from the threat model, TC-SEC-01 to TC-SEC-14.

TC-SEC-03 is the same check as TC-S-18, so it is covered in test_status_pages.py.
"""

import re
from datetime import date, datetime, time, timedelta

import pytest

from app import create_app
from app.extensions import db
from app.models import Booking, Equipment, User
from config import TestConfig

PASSWORD = "test-password-123"  # same as TEST_PASSWORD in conftest.py
TOMORROW = datetime.combine(date.today() + timedelta(days=1), time(10))


class CsrfOnConfig(TestConfig):
    WTF_CSRF_ENABLED = True


@pytest.fixture
def csrf_client():
    """A separate app with CSRF protection switched on, as in production."""
    app = create_app(CsrfOnConfig)
    with app.app_context():
        db.create_all()
        user = User(name="Test Staff", email="staff@test.example", role="staff")
        user.set_password(PASSWORD)
        db.session.add(user)
        db.session.commit()
        yield app.test_client()
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


def test_tc_sec_01_staff_cannot_cancel_another_users_booking(
    client, users, equipment, login, make_booking
):
    booking = make_booking(
        equipment["available"], users["technician"], TOMORROW, TOMORROW + timedelta(hours=1)
    )
    login("staff@test.example")

    response = client.post(f"/bookings/{booking.id}/cancel")

    assert response.status_code == 403
    assert db.session.get(Booking, booking.id).status == "active"


def test_tc_sec_02_tampered_status_change_is_refused(client, users, equipment, login):
    item = equipment["out_of_service"]
    login("technician@test.example")

    # "available" is never offered for out-of-service equipment
    response = client.post(
        f"/status/{item.id}", data={"status": "available"}, follow_redirects=True
    )

    assert b"TEST-004 cannot change from out of service to available." in response.data
    assert db.session.get(Equipment, item.id).status == "out_of_service"


@pytest.mark.parametrize(
    "next_page",
    [
        pytest.param("https://evil.example", id="TC-SEC-04"),
        pytest.param("//evil.example", id="TC-SEC-05"),
        # Browsers read a backslash as a slash, and ignore extra slashes
        pytest.param("/\\evil.example", id="TC-SEC-12"),
        pytest.param("///evil.example", id="TC-SEC-13"),
        pytest.param("evil.example", id="TC-SEC-14"),
    ],
)
def test_login_ignores_outside_redirects(client, users, next_page):
    response = client.post(
        "/login",
        query_string={"next": next_page},
        data={"email": "staff@test.example", "password": PASSWORD},
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_tc_sec_11_login_returns_to_a_page_on_this_site(client, users):
    response = client.post(
        "/login",
        query_string={"next": "/bookings/"},
        data={"email": "staff@test.example", "password": PASSWORD},
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/bookings/"


def test_tc_sec_06_logout_by_get_is_refused(client, users, login):
    login("staff@test.example")

    response = client.get("/logout")

    assert response.status_code == 405
    assert client.get("/bookings/").status_code == 200  # still logged in


def test_tc_sec_07_login_without_csrf_token_is_refused(csrf_client):
    data = {"email": "staff@test.example", "password": PASSWORD}

    response = csrf_client.post("/login", data=data)

    assert response.status_code == 400

    # Control: the same login with a real token works
    page = csrf_client.get("/login").get_data(as_text=True)
    data["csrf_token"] = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    assert csrf_client.post("/login", data=data).status_code == 302


def test_tc_sec_08_same_message_for_unknown_email(client, users):
    wrong_password = client.post(
        "/login", data={"email": "staff@test.example", "password": "wrong-password"}
    )
    unknown_email = client.post(
        "/login", data={"email": "nobody@test.example", "password": "wrong-password"}
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert b"Invalid email or password" in wrong_password.data
    assert b"Invalid email or password" in unknown_email.data


def test_tc_sec_09_staff_only_see_own_bookings(client, users, equipment, login, make_booking):
    end = TOMORROW + timedelta(hours=1)
    make_booking(equipment["available"], users["staff"], TOMORROW, end)
    make_booking(equipment["booked"], users["technician"], TOMORROW, end)
    login("staff@test.example")

    response = client.get("/bookings/")

    assert b"My bookings" in response.data
    assert b"TEST-001" in response.data
    assert b"TEST-002" not in response.data
    assert b"Booked by" not in response.data


@pytest.mark.parametrize("page", ["/status/", "/bookings/", "/bookings/new"])
def test_tc_sec_10_logged_out_user_is_sent_to_login(client, page):
    response = client.get(page)

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/login?next=")
