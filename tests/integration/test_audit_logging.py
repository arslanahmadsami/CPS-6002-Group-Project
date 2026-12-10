"""Audit trail, logging and error pages (R8.1, R8.2, R8), TC-A-07 to TC-A-16, TC-LOG, TC-ERR."""

import logging
from datetime import date, datetime, time, timedelta

import pytest

from app import create_app
from app.extensions import db
from app.models import AuditEvent
from config import TestConfig

TOMORROW = datetime.combine(date.today() + timedelta(days=1), time(10))


def events(action):
    return AuditEvent.query.filter_by(action=action).all()


def test_tc_a_07_login_is_recorded(users, login):
    login("staff@test.example")

    [event] = events("login")
    assert event.user.email == "staff@test.example"


def test_tc_a_08_failed_login_is_recorded_with_masked_email(users, login):
    login("staff@test.example", "wrong-password")

    [event] = events("failed_login")
    assert event.user is None
    assert event.details == "email=s***@test.example"


def test_tc_a_09_password_typed_as_email_is_not_logged(users, login, caplog):
    login("MySecretPass1", "anything")

    assert "mysecretpass1" not in caplog.text.lower()
    assert events("failed_login")[0].details == "email=***"


def test_tc_a_10_successful_login_does_not_log_email(users, login, caplog):
    login("staff@test.example")

    assert "staff@test.example" not in caplog.text


def test_tc_a_11_booking_is_recorded(client, users, equipment, login):
    login("staff@test.example")
    client.post(
        "/bookings/new",
        data={
            "equipment_id": str(equipment["available"].id),
            "date": TOMORROW.date().isoformat(),
            "start_time": "10:00",
            "end_time": "11:00",
            "purpose": "Lab session",
        },
    )

    [event] = events("booking_created")
    assert event.user.email == "staff@test.example"
    assert "TEST-001" in event.details


def test_tc_a_12_cancellation_is_recorded(client, users, equipment, login, make_booking):
    booking = make_booking(
        equipment["available"], users["staff"], TOMORROW, TOMORROW + timedelta(hours=1)
    )
    login("staff@test.example")
    client.post(f"/bookings/{booking.id}/cancel")

    [event] = events("booking_cancelled")
    assert event.details == f"booking {booking.id}: TEST-001"


def test_tc_a_13_refused_cancel_is_recorded(
    client, users, equipment, login, make_booking, caplog
):
    booking = make_booking(
        equipment["available"], users["technician"], TOMORROW, TOMORROW + timedelta(hours=1)
    )
    login("staff@test.example")
    client.post(f"/bookings/{booking.id}/cancel")

    [event] = events("cancel_refused")
    assert event.user.email == "staff@test.example"
    warnings = [r.message for r in caplog.records if r.levelno == logging.WARNING]
    assert any("cancel_refused" in message for message in warnings)


def test_tc_a_14_user_creation_is_recorded(client, users, login):
    login("admin@test.example")
    client.post(
        "/users/new",
        data={
            "name": "New Person",
            "email": "new.person@test.example",
            "role": "staff",
            "password": "password1",
        },
    )

    [event] = events("user_created")
    assert event.user.email == "admin@test.example"
    assert "(staff)" in event.details


def test_tc_a_15_refused_status_change_is_recorded(client, users, equipment, login):
    login("technician@test.example")
    client.post(f"/status/{equipment['out_of_service'].id}", data={"status": "available"})

    [event] = events("status_change_refused")
    assert event.details == "TEST-004: out_of_service -> 'available'"


def test_tc_a_16_logout_is_recorded(client, users, login):
    login("staff@test.example")
    client.post("/logout")

    [event] = events("logout")
    assert event.user.email == "staff@test.example"


def test_tc_log_01_each_response_has_its_own_request_id(client):
    first = client.get("/login").headers["X-Request-ID"]
    second = client.get("/login").headers["X-Request-ID"]

    assert len(first) == 8
    assert first != second


class FileLogConfig(TestConfig):
    LOG_TO_FILE = True


@pytest.fixture
def file_log_app(tmp_path):
    FileLogConfig.LOG_FILE = str(tmp_path / "app.log")
    app = create_app(FileLogConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
    # the app logger is shared, so remove the file handler again
    for handler in list(app.logger.handlers):
        if isinstance(handler, logging.FileHandler):
            app.logger.removeHandler(handler)
            handler.close()


def test_tc_log_02_log_file_lines_carry_the_request_id(file_log_app):
    response = file_log_app.test_client().post(
        "/login", data={"email": "nobody@test.example", "password": "wrong"}
    )
    request_id = response.headers["X-Request-ID"]

    with open(file_log_app.config["LOG_FILE"], encoding="utf-8") as log_file:
        log_text = log_file.read()
    assert f"[{request_id}]" in log_text
    assert "failed_login" in log_text
    assert "nobody@test.example" not in log_text


def test_tc_err_01_unknown_page_shows_friendly_404(client):
    response = client.get("/no-such-page")

    assert response.status_code == 404
    assert b"Page not found" in response.data


class ErrorPageConfig(TestConfig):
    PROPAGATE_EXCEPTIONS = False  # show the 500 page instead of raising in tests


def test_tc_err_02_server_error_shows_friendly_500_with_reference(caplog):
    app = create_app(ErrorPageConfig)

    @app.route("/broken")
    def broken():
        raise RuntimeError("database exploded")

    response = app.test_client().get("/broken")

    assert response.status_code == 500
    assert b"Something went wrong" in response.data
    assert response.headers["X-Request-ID"].encode() in response.data
    assert b"database exploded" not in response.data  # no internal details shown
    assert "database exploded" in caplog.text  # but the full error is logged
