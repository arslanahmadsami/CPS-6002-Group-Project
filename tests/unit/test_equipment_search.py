"""Q1 unit tests: inventory search and filters (R1.5 to R1.7).

EP on the search text (empty / matches one field / no match / special
characters) and BVA on its length (100 / 101).
"""

import pytest

from app.equipment import SEARCH_MAX_LENGTH, search_equipment
from tests.factories import make_equipment


@pytest.fixture
def inventory(app):
    make_equipment("OSC-001", "Digital oscilloscope", "Physics Lab", "available", "4 channels")
    make_equipment("OSC-002", "Digital oscilloscope", "Physics Lab", "out_of_service")
    make_equipment("MIC-001", "Compound microscope", "Biology Lab", "available", "100% optics")
    make_equipment("CEN-001", "Centrifuge", "Chemistry Lab", "booked", "max_speed 15000")


def tags(results):
    return [item.asset_tag for item in results]


def test_empty_search_returns_everything_sorted_by_asset_tag(inventory):
    results, error = search_equipment()
    assert error is None
    assert tags(results) == ["CEN-001", "MIC-001", "OSC-001", "OSC-002"]


@pytest.mark.parametrize("query, expected", [
    ("osc-", ["OSC-001", "OSC-002"]),       # asset tag, lower case
    ("osc", ["MIC-001", "OSC-001", "OSC-002"]),  # also inside "microscope"
    ("MICROSCOPE", ["MIC-001"]),            # name, upper case
    ("chemistry", ["CEN-001"]),             # location
    ("4 channels", ["OSC-001"]),            # description
    ("scope", ["MIC-001", "OSC-001", "OSC-002"]),  # part of a word
    ("nothing like this", []),              # no match
])
def test_search_text_matches_any_field_ignoring_case(inventory, query, expected):
    results, error = search_equipment(query)
    assert error is None
    assert tags(results) == expected


@pytest.mark.parametrize("query, expected", [
    ("%", ["MIC-001"]),      # only the item whose description contains "%"
    ("_", ["CEN-001"]),      # only the item whose description contains "_"
    ("100%", ["MIC-001"]),
])
def test_like_wildcards_are_matched_literally(inventory, query, expected):
    results, _ = search_equipment(query)
    assert tags(results) == expected


def test_status_filter(inventory):
    results, _ = search_equipment(status="out_of_service")
    assert tags(results) == ["OSC-002"]


def test_location_filter(inventory):
    results, _ = search_equipment(location="Physics Lab")
    assert tags(results) == ["OSC-001", "OSC-002"]


def test_text_and_filters_combine(inventory):
    results, _ = search_equipment("oscilloscope", status="available", location="Physics Lab")
    assert tags(results) == ["OSC-001"]


def test_filters_with_no_match_return_empty_list(inventory):
    results, error = search_equipment("microscope", location="Physics Lab")
    assert error is None
    assert results == []


@pytest.mark.parametrize("length, valid", [
    (SEARCH_MAX_LENGTH - 1, True), (SEARCH_MAX_LENGTH, True), (SEARCH_MAX_LENGTH + 1, False)
])
def test_search_text_length_boundary(inventory, length, valid):
    _, error = search_equipment("a" * length)
    assert (error is None) is valid


def test_surrounding_spaces_are_ignored(inventory):
    results, _ = search_equipment("   osc-002   ")
    assert tags(results) == ["OSC-002"]


def test_invalid_status_filter_is_an_error(inventory):
    results, error = search_equipment(status="broken")
    assert results == []
    assert error == "Choose a valid status."
