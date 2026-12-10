"""Email masking for the log (R8.2), TC-A-01 to TC-A-06."""

import pytest

from app.audit import mask_email


@pytest.mark.parametrize(
    "typed, expected",
    [
        pytest.param("priya.shah@lab.example", "p***@lab.example", id="TC-A-01"),
        pytest.param("a@lab.example", "a***@lab.example", id="TC-A-02"),
        pytest.param("MySecretPass1", "***", id="TC-A-03"),  # password typed in the email box
        pytest.param("", "***", id="TC-A-04"),
        pytest.param("@lab.example", "***", id="TC-A-05"),
        pytest.param("name@", "***", id="TC-A-06"),
    ],
)
def test_mask_email(typed, expected):
    assert mask_email(typed) == expected
