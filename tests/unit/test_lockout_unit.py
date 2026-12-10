"""BVA for the end of an account lock (R6.6), TC-L-10 to TC-L-12."""

from datetime import datetime, timedelta

import pytest

from app.auth import is_locked
from app.models import User

LOCK_ENDS = datetime(2026, 12, 9, 9, 15)


@pytest.mark.parametrize(
    "now, locked",
    [
        pytest.param(LOCK_ENDS - timedelta(seconds=1), True, id="TC-L-10"),
        pytest.param(LOCK_ENDS, False, id="TC-L-11"),
        pytest.param(LOCK_ENDS + timedelta(seconds=1), False, id="TC-L-12"),
    ],
)
def test_lock_end_boundary(now, locked):
    user = User(name="Test", email="staff@test.example", role="staff", locked_until=LOCK_ENDS)

    assert is_locked(user, now) is locked

