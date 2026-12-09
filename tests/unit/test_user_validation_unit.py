"""EP and BVA for the Add user form (R6.5), TC-U-01 to TC-U-18."""

import pytest

from app.models import User
from app.users import validate_new_user

DOMAIN = "@test.example"


def valid_form(**changes):
    form = {
        "name": "New User",
        "email": "new.user@test.example",
        "role": "staff",
        "password": "password1",
    }
    form.update(changes)
    return form


def email_of_length(length):
    return "a" * (length - len(DOMAIN)) + DOMAIN


@pytest.mark.parametrize(
    "field, value, expected_error",
    [
        pytest.param("name", "", "Name is required.", id="TC-U-01"),
        pytest.param("name", "   ", "Name is required.", id="TC-U-02"),
        pytest.param("name", "A", None, id="TC-U-03"),
        pytest.param("name", "A" * 100, None, id="TC-U-04"),
        pytest.param("name", "A" * 101, "Name must be at most 100 characters.", id="TC-U-05"),
        pytest.param(
            "password", "a" * 7, "Password must be at least 8 characters.", id="TC-U-06"
        ),
        pytest.param("password", "a" * 8, None, id="TC-U-07"),
        pytest.param("email", "not-an-email", "Enter a valid email address.", id="TC-U-08"),
        pytest.param("email", "new.user@test.example", None, id="TC-U-09"),
        pytest.param("email", email_of_length(120), None, id="TC-U-12"),
        pytest.param(
            "email", email_of_length(121), "Enter a valid email address.", id="TC-U-13"
        ),
        pytest.param("role", "technician", None, id="TC-U-14"),
        pytest.param("role", "superadmin", "Choose a valid role.", id="TC-U-15"),
        pytest.param("role", "", "Choose a valid role.", id="TC-U-16"),
    ],
)
def test_add_user_field_rules(app, field, value, expected_error):
    _, errors = validate_new_user(valid_form(**{field: value}))

    if expected_error is None:
        assert errors == {}
    else:
        assert errors == {field: expected_error}


@pytest.mark.parametrize(
    "email",
    [
        pytest.param("staff@test.example", id="TC-U-10"),
        pytest.param("STAFF@Test.Example", id="TC-U-11"),
    ],
)
def test_duplicate_email_is_refused(users, email):
    _, errors = validate_new_user(valid_form(email=email))

    assert errors == {"email": "A user with this email already exists."}


def test_tc_u_18_missing_fields_are_reported_not_filled_in(app):
    # A tampered form can leave fields out completely
    cleaned, errors = validate_new_user({})

    assert cleaned == {"name": "", "email": "", "role": "", "password": ""}
    assert errors == {
        "name": "Name is required.",
        "email": "Enter a valid email address.",
        "role": "Choose a valid role.",
        "password": "Password must be at least 8 characters.",
    }


def test_tc_u_17_password_is_stored_as_a_hash(app):
    user = User(name="New User", email="new.user@test.example", role="staff")
    user.set_password("password1")

    assert user.password_hash != "password1"
    assert "password1" not in user.password_hash
    assert user.check_password("password1")
    assert not user.check_password("password2")
