"""Q1 unit tests: equipment form validation (R1.2, R1.3).

Test design: equivalence partitioning (EP) and boundary value analysis (BVA).
The partitions and boundaries are listed in docs/testing/member-b-test-design.md
(tables EQ-1 to EQ-5); each test id below matches a row there.
"""

import pytest

from app.equipment import validate_equipment
from tests.factories import make_equipment


def form(**changes):
    """A valid form; each test changes one field."""
    data = {"asset_tag": "MIC-001", "name": "Microscope", "location": "Lab 1",
            "description": "", "status": "available"}
    data.update(changes)
    return data


def test_valid_form_has_no_errors(app):
    cleaned, errors = validate_equipment(form())
    assert errors == {}
    assert cleaned["asset_tag"] == "MIC-001"


# --- EQ-1 asset tag: pattern 2-5 letters, dash, 3 digits -------------------

@pytest.mark.parametrize("tag", [
    "AB-123",      # 2 letters: lower boundary
    "ABC-123",     # inside the valid partition
    "ABCDE-123",   # 5 letters: upper boundary
    "SPEC-001",
    "mic-001",     # lower case is accepted and stored in upper case
    "  MIC-001  ",  # surrounding spaces are removed
])
def test_asset_tag_valid_partitions(app, tag):
    cleaned, errors = validate_equipment(form(asset_tag=tag))
    assert "asset_tag" not in errors
    assert cleaned["asset_tag"] == tag.strip().upper()


@pytest.mark.parametrize("tag", [
    "A-123",       # 1 letter: just below the lower boundary
    "ABCDEF-123",  # 6 letters: just above the upper boundary
    "MIC-01",      # 2 digits
    "MIC-0001",    # 4 digits
    "MIC001",      # no dash
    "MIC_001",     # wrong separator
    "M1C-001",     # digit in the letters part
    "MIC-00A",     # letter in the digits part
    "MIC-001X",    # extra character at the end
    "ÄBC-001",     # non-ASCII letter
])
def test_asset_tag_invalid_format(app, tag):
    _, errors = validate_equipment(form(asset_tag=tag))
    assert errors["asset_tag"].startswith("Asset tag must be")


@pytest.mark.parametrize("tag", ["", "   "])
def test_asset_tag_is_required(app, tag):
    _, errors = validate_equipment(form(asset_tag=tag))
    assert errors["asset_tag"] == "Asset tag is required."


def test_duplicate_asset_tag_is_refused_ignoring_case(app):
    make_equipment(asset_tag="MIC-001")
    _, errors = validate_equipment(form(asset_tag="mic-001"))
    assert errors["asset_tag"] == "Another item already uses this asset tag."


def test_editing_an_item_may_keep_its_own_asset_tag(app):
    item = make_equipment(asset_tag="MIC-001")
    _, errors = validate_equipment(form(asset_tag="MIC-001"), existing_id=item.id)
    assert "asset_tag" not in errors


def test_editing_an_item_cannot_take_another_items_tag(app):
    make_equipment(asset_tag="MIC-001")
    other = make_equipment(asset_tag="MIC-002")
    _, errors = validate_equipment(form(asset_tag="MIC-001"), existing_id=other.id)
    assert "asset_tag" in errors


# --- EQ-2 / EQ-3 name and location: required, 1 to 100 characters ---------

@pytest.mark.parametrize("field", ["name", "location"])
@pytest.mark.parametrize("length, valid", [
    (0, False),    # empty: invalid partition
    (1, True),     # lower boundary
    (2, True),
    (99, True),
    (100, True),   # upper boundary
    (101, False),  # just above
])
def test_name_and_location_length_boundaries(app, field, length, valid):
    _, errors = validate_equipment(form(**{field: "x" * length}))
    assert (field not in errors) is valid


@pytest.mark.parametrize("field, label", [("name", "Name"), ("location", "Location")])
def test_name_and_location_only_spaces_count_as_empty(app, field, label):
    _, errors = validate_equipment(form(**{field: "     "}))
    assert errors[field] == f"{label} is required."


def test_name_over_maximum_message(app):
    _, errors = validate_equipment(form(name="x" * 101))
    assert errors["name"] == "Name must be at most 100 characters."


def test_length_is_measured_after_trimming_spaces(app):
    # 100 characters plus spaces around them is still valid (BVA after trimming)
    cleaned, errors = validate_equipment(form(name="  " + "x" * 100 + "  "))
    assert "name" not in errors
    assert len(cleaned["name"]) == 100


# --- EQ-4 description: optional, at most 500 -------------------------------

@pytest.mark.parametrize("length, valid", [(0, True), (1, True), (500, True), (501, False)])
def test_description_length_boundaries(app, length, valid):
    _, errors = validate_equipment(form(description="d" * length))
    assert ("description" not in errors) is valid


# --- EQ-5 status ----------------------------------------------------------

@pytest.mark.parametrize("status", ["available", "booked", "under_maintenance", "out_of_service"])
def test_every_allowed_status_is_accepted(app, status):
    _, errors = validate_equipment(form(status=status))
    assert "status" not in errors


@pytest.mark.parametrize("status", ["broken", "AVAILABLE", "available "])
def test_unknown_status_is_refused(app, status):
    _, errors = validate_equipment(form(status=status))
    # "available " is trimmed and so valid; the others are not
    assert ("status" in errors) is (status.strip() != "available")


def test_missing_status_defaults_to_available(app):
    data = form()
    del data["status"]
    cleaned, errors = validate_equipment(data)
    assert errors == {}
    assert cleaned["status"] == "available"


def test_all_errors_are_reported_together(app):
    _, errors = validate_equipment(
        {"asset_tag": "", "name": "", "location": "", "description": "x" * 501, "status": "x"}
    )
    assert set(errors) == {"asset_tag", "name", "location", "description", "status"}
