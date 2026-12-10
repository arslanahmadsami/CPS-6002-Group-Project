"""Q2 end-to-end journeys in a real browser (Playwright).

Each test is one user journey from login to result, through the same pages
a person would use. Data: the synthetic seed data (see app/seed.py).
"""

import re

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import ADMIN, STAFF, TECHNICIAN

pytestmark = pytest.mark.browser


def test_staff_searches_and_reports_a_high_fault(page, log_in):
    log_in(STAFF)
    page.get_by_test_id("nav-equipment").click()

    page.get_by_label("Search", exact=True).fill("oscilloscope")
    page.get_by_label("Status").select_option("available")
    page.get_by_test_id("search-submit").click()
    expect(page.get_by_test_id("result-count")).to_have_text("1 item found.")

    page.get_by_role("link", name="OSC-001").click()
    expect(page.get_by_test_id("equipment-status")).to_have_text("Available")
    page.get_by_test_id("report-fault-link").click()

    # The equipment is already chosen because we came from its page
    expect(page.get_by_label("Equipment")).to_have_value(re.compile(r"\d+"))
    page.get_by_label("Title").fill("Trigger does not work")
    page.get_by_label("Description").fill("Edge trigger never fires on channel 1.")
    page.get_by_label("High").check()
    page.get_by_test_id("fault-submit").click()

    expect(page.get_by_test_id("flash-success")).to_contain_text(
        "Equipment is now under maintenance. A maintenance task has been scheduled."
    )
    page.get_by_role("link", name="OSC-001").first.click()
    expect(page.get_by_test_id("equipment-status")).to_have_text("Under maintenance")


def test_staff_sees_validation_errors_then_fixes_them(page, log_in):
    log_in(STAFF)
    page.goto("/faults/new")
    page.get_by_label("Title").fill("abc")
    page.get_by_test_id("fault-submit").click()

    expect(page.get_by_test_id("form-errors")).to_be_visible()
    expect(page.get_by_test_id("error-equipment_id")).to_be_visible()
    expect(page.get_by_test_id("error-title")).to_have_text("Title must be at least 5 characters.")
    expect(page.get_by_label("Title")).to_have_value("abc")       # input kept

    page.get_by_label("Equipment").select_option(
        label="BAL-001: Analytical balance (Chemistry Lab 1.02)")
    page.get_by_label("Title").fill("Reading drifts")
    page.get_by_label("Description").fill("Display drifts by 0.3 mg over a minute.")
    page.get_by_test_id("fault-submit").click()
    expect(page.get_by_test_id("flash-success")).to_contain_text("reported for BAL-001")


def test_technician_works_through_the_fault_workflow(page, log_in):
    # A staff member reports a high fault on the centrifuge ...
    log_in(STAFF)
    page.goto("/faults/new")
    page.get_by_label("Equipment").select_option(
        label="CEN-001: Benchtop centrifuge (Chemistry Lab 1.02)")
    page.get_by_label("Title").fill("Imbalance alarm")
    page.get_by_label("Description").fill("Alarm sounds even when the rotor is balanced.")
    page.get_by_label("High").check()
    page.get_by_test_id("fault-submit").click()
    page.get_by_test_id("logout-button").click()

    # ... a technician starts and completes the automatic task ...
    log_in(TECHNICIAN)
    page.get_by_test_id("nav-maintenance").click()
    row = page.locator("tr", has_text="Investigate fault: Imbalance alarm")
    row.get_by_label(re.compile("New status")).select_option("in_progress")
    row.get_by_role("button", name=re.compile("Update")).click()
    expect(page.get_by_test_id("flash-success")).to_contain_text("CEN-001 is under maintenance.")

    row = page.locator("tr", has_text="Investigate fault: Imbalance alarm")
    row.get_by_label(re.compile("New status")).select_option("completed")
    row.get_by_role("button", name=re.compile("Update")).click()
    # CEN-001 also has an overdue "Annual safety service" task, which is still
    # open, so the equipment must stay under maintenance (R4.7)
    expect(page.get_by_test_id("flash-success")).to_contain_text("CEN-001 is under maintenance.")

    # ... and resolves the fault
    page.get_by_test_id("nav-faults").click()
    row = page.locator("tr", has_text="Imbalance alarm")
    row.get_by_label(re.compile("New status")).select_option("resolved")
    row.get_by_role("button", name=re.compile("Update")).click()
    expect(page.locator("tr", has_text="Imbalance alarm")).to_have_count(0)


def test_technician_sees_and_clears_overdue_maintenance(page, log_in):
    log_in(TECHNICIAN)
    page.get_by_test_id("nav-maintenance").click()
    expect(page.get_by_test_id("overdue-banner")).to_contain_text("1 task overdue.")

    page.get_by_role("link", name="Show overdue tasks").click()
    row = page.locator("tr", has_text="Annual safety service")
    expect(row).to_contain_text("Overdue by 5 days")

    row.get_by_label(re.compile("New status")).select_option("completed")
    row.get_by_role("button", name=re.compile("Update")).click()
    expect(page.get_by_test_id("no-tasks")).to_be_visible()
    expect(page.get_by_test_id("overdue-banner")).to_have_count(0)


def test_admin_adds_finds_and_deletes_equipment(page, log_in):
    log_in(ADMIN)
    page.get_by_test_id("nav-equipment").click()
    page.get_by_test_id("add-equipment").click()

    page.get_by_label("Asset tag").fill("LASER-01")
    page.get_by_label("Name", exact=True).fill("Laser cutter")
    page.get_by_label("Location").fill("Engineering Workshop")
    page.get_by_test_id("equipment-submit").click()
    expect(page.get_by_test_id("error-asset_tag")).to_be_visible()

    page.get_by_label("Asset tag").fill("las-001")
    page.get_by_test_id("equipment-submit").click()
    expect(page.get_by_test_id("equipment-heading")).to_have_text("LAS-001: Laser cutter")

    page.get_by_test_id("nav-equipment").click()
    page.get_by_label("Location").select_option("Engineering Workshop")
    page.get_by_test_id("search-submit").click()
    expect(page.get_by_test_id("result-count")).to_have_text("2 items found.")

    page.get_by_role("link", name="LAS-001").click()
    page.get_by_test_id("delete-equipment").click()
    expect(page.get_by_test_id("flash-success")).to_have_text("LAS-001 deleted.")


def test_technician_views_report_and_downloads_csv(page, log_in):
    log_in(TECHNICIAN)
    page.get_by_test_id("nav-reports").click()
    expect(page.get_by_test_id("eq-total")).to_have_text("10")
    expect(page.get_by_test_id("fault-total")).to_have_text("2")
    expect(page.get_by_test_id("overdue-heading")).to_have_text("Overdue tasks: 1")

    # The browser itself blocks 0 (min="1") ...
    period = page.get_by_label("Period in days (1 to 365)")
    period.fill("0")
    page.get_by_role("button", name="Update").click()
    assert period.evaluate("el => el.validity.rangeUnderflow") is True
    # ... and if the check is bypassed, the server refuses it too
    page.goto("/reports/?days=0")
    expect(page.get_by_test_id("period-error")).to_be_visible()
    page.get_by_label("Period in days (1 to 365)").fill("7")
    page.get_by_role("button", name="Update").click()
    expect(page.get_by_test_id("faults-in-period")).to_contain_text("in the last 7 days")

    with page.expect_download() as download_info:
        page.get_by_test_id("csv-link").click()
    content = open(download_info.value.path(), encoding="utf-8").read()
    assert "equipment,Total,10" in content


def test_staff_cannot_reach_maintenance_or_reports(page, log_in):
    log_in(STAFF)
    expect(page.get_by_test_id("nav-maintenance")).to_have_count(0)
    expect(page.get_by_test_id("nav-reports")).to_have_count(0)
    page.goto("/reports/")
    expect(page.get_by_test_id("forbidden-heading")).to_be_visible()
