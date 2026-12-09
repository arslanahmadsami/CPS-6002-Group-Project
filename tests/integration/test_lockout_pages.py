"""Account lockout (R6.6), TC-L-01 to TC-L-09, TC-L-13 and TC-L-14.

TC-K-01 covers 5 failures then locked. TC-L-10 to TC-L-12 are in tests/unit.
"""

import logging
from datetime import datetime, timedelta

from app.extensions import db
from app.models import AuditEvent, User

LOCKED = b"This account is temporarily locked. Try again later."


def fail_logins(login, times, email="staff@test.example"):
    for _ in range(times):
        login(email, "wrong-password")


def staff():
    return User.query.filter_by(email="staff@test.example").one()


def test_tc_l_01_four_failures_do_not_lock(users, login):
    fail_logins(login, 4)

    response = login("staff@test.example")

    assert b"Welcome, Test Staff." in response.data


def test_tc_l_02_successful_login_resets_the_count(client, users, login):
    fail_logins(login, 4)
    login("staff@test.example")
    client.post("/logout")
    fail_logins(login, 4)  # 8 failures in total, but never 5 in a row

    response = login("staff@test.example")

    assert b"Welcome, Test Staff." in response.data


def test_tc_l_03_lock_lasts_15_minutes(users, login):
    before = datetime.now()
    fail_logins(login, 5)

    locked_until = staff().locked_until
    assert before + timedelta(minutes=15) <= locked_until
    assert locked_until <= datetime.now() + timedelta(minutes=15)


def test_tc_l_04_login_works_again_after_the_lock_ends(users, login):
    fail_logins(login, 5)
    user = staff()
    user.locked_until = datetime.now() - timedelta(seconds=1)  # lock has just ended
    db.session.commit()

    response = login("staff@test.example")

    assert b"Welcome, Test Staff." in response.data


def test_tc_l_05_still_locked_just_before_the_end(users, login):
    fail_logins(login, 5)
    user = staff()
    user.locked_until = datetime.now() + timedelta(seconds=30)
    db.session.commit()

    response = login("staff@test.example")

    assert LOCKED in response.data


def test_tc_l_06_wrong_password_while_locked_shows_locked_message(users, login):
    fail_logins(login, 5)

    response = login("staff@test.example", "another-wrong-password")

    assert LOCKED in response.data
    assert b"Invalid email or password" not in response.data


def test_tc_l_07_other_accounts_are_not_affected(users, login):
    fail_logins(login, 5)

    response = login("technician@test.example")

    assert b"Welcome, Test Technician." in response.data


def test_tc_l_08_lock_is_recorded_in_audit_trail(users, login):
    fail_logins(login, 5)

    [event] = AuditEvent.query.filter_by(action="account_locked").all()
    assert event.details == f"user {staff().id} for 15 minutes"


def test_tc_l_09_unknown_email_never_locks_or_crashes(users, login):
    fail_logins(login, 6, email="nobody@test.example")

    response = login("nobody@test.example", "wrong-password")

    assert b"Invalid email or password" in response.data
    assert AuditEvent.query.filter_by(action="account_locked").count() == 0


def test_tc_l_13_count_starts_again_after_a_lock(users, login):
    fail_logins(login, 5)
    user = staff()
    user.locked_until = datetime.now() - timedelta(seconds=1)
    db.session.commit()

    # R6.6: 5 failures in a row are needed again, so 4 must not lock
    fail_logins(login, 4)
    response = login("staff@test.example")

    assert b"Welcome, Test Staff." in response.data


def test_tc_l_14_lock_is_logged_as_a_warning(users, login, caplog):
    fail_logins(login, 5)

    warnings = [r.message for r in caplog.records if r.levelno == logging.WARNING]
    assert any("account_locked" in message for message in warnings)
