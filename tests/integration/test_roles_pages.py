"""Page access and login (R6.1 to R6.6, R8.2), TC-P-01 to TC-P-09, TC-K-01 and TC-K-02."""

import pytest

from app.models import User


@pytest.mark.parametrize(
    "role, expected_status",
    [
        pytest.param("admin", 200, id="TC-P-01"),
        pytest.param("technician", 403, id="TC-P-02"),
        pytest.param("staff", 403, id="TC-P-03"),
    ],
)
def test_users_page_access_by_role(client, users, login, role, expected_status):
    login(f"{role}@test.example")

    response = client.get("/users/")

    assert response.status_code == expected_status
    if expected_status == 403:
        assert b"Access denied" in response.data


def test_tc_p_04_logged_out_user_is_sent_to_login(client):
    response = client.get("/users/")

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/login?next=")


def test_tc_p_05_correct_login(users, login):
    response = login("staff@test.example")

    assert b"Welcome, Test Staff." in response.data


def test_tc_p_06_wrong_password(client, users):
    response = client.post(
        "/login", data={"email": "staff@test.example", "password": "wrong-password"}
    )

    assert response.status_code == 401
    assert b"Invalid email or password" in response.data


def test_tc_p_07_email_is_not_case_sensitive(users, login):
    response = login("  STAFF@Test.Example  ")

    assert b"Welcome, Test Staff." in response.data


def test_tc_p_08_admin_adds_a_user(client, users, login):
    login("admin@test.example")

    response = client.post(
        "/users/new",
        data={
            "name": "New Person",
            "email": "new.person@test.example",
            "role": "staff",
            "password": "password1",
        },
        follow_redirects=True,
    )

    assert b"User new.person@test.example created." in response.data
    assert User.query.filter_by(email="new.person@test.example").one().role == "staff"


def test_tc_p_09_invalid_role_is_refused(client, users, login):
    login("admin@test.example")

    response = client.post(
        "/users/new",
        data={
            "name": "New Person",
            "email": "new.person@test.example",
            "role": "superadmin",
            "password": "password1",
        },
    )

    assert response.status_code == 400
    assert b"Choose a valid role." in response.data
    assert User.query.filter_by(email="new.person@test.example").first() is None


# Regression test for #7
def test_tc_k_01_account_locked_after_5_failed_logins(users, login):
    for _ in range(5):
        login("staff@test.example", "wrong-password")

    response = login("staff@test.example")

    assert b"Welcome" not in response.data
    assert b"This account is temporarily locked. Try again later." in response.data


# Regression test for #16
def test_tc_k_02_failed_login_does_not_log_full_email(users, login, caplog):
    login("staff@test.example", "wrong-password")

    assert "staff@test.example" not in caplog.text
