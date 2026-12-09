"""Decision table for role permissions (R6.2), TC-R-01 to TC-R-33."""

import pytest
from flask_login import AnonymousUserMixin

from app.models import User
from app.permissions import can

ACTIONS = [
    "view_equipment",
    "manage_equipment",
    "change_status",
    "book_equipment",
    "cancel_own_booking",
    "cancel_any_booking",
    "report_fault",
    "manage_maintenance",
    "view_reports",
    "manage_users",
]

# Expected results typed in from the permissions table in docs/requirements.md
ALLOWED = {
    "admin": set(ACTIONS),
    "technician": {
        "view_equipment",
        "change_status",
        "book_equipment",
        "cancel_own_booking",
        "report_fault",
        "manage_maintenance",
        "view_reports",
    },
    "staff": {"view_equipment", "book_equipment", "cancel_own_booking", "report_fault"},
}

DECISION_TABLE = []
for role in ("admin", "technician", "staff"):
    for action in ACTIONS:
        number = len(DECISION_TABLE) + 1
        DECISION_TABLE.append(
            pytest.param(role, action, action in ALLOWED[role], id=f"TC-R-{number:02d}")
        )


@pytest.mark.parametrize("role, action, expected", DECISION_TABLE)
def test_decision_table(role, action, expected):
    user = User(name="Test", email=f"{role}@test.example", role=role)

    assert can(user, action) is expected


def test_tc_r_31_logged_out_user_can_do_nothing():
    for action in ACTIONS:
        assert can(AnonymousUserMixin(), action) is False
        assert can(None, action) is False


def test_tc_r_32_unknown_action_is_refused_even_for_admin():
    admin = User(name="Test", email="admin@test.example", role="admin")

    assert can(admin, "delete_everything") is False


def test_tc_r_33_something_that_is_not_a_user_is_refused():
    # Fail closed: no is_authenticated attribute means no access
    assert can(object(), "view_equipment") is False
