"""Q3 accessibility: automated axe-core scans against WCAG 2.2 AA, and
keyboard-only checks.

axe-core finds roughly a third to a half of WCAG problems automatically, so
these tests are combined with the manual keyboard checks below and the
usability review in docs/testing/member-b-accessibility-usability.md.

Each scan's full result is saved to reports/accessibility/ as evidence.
"""

import json
import re
from pathlib import Path

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import expect

from tests.e2e.conftest import ADMIN, STAFF, TECHNICIAN

pytestmark = pytest.mark.browser

WCAG_22_AA = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]
REPORT_DIR = Path("reports/accessibility")
axe = Axe()


def scan(page, name):
    """Run axe on the current page; save the result; return the violations."""
    results = axe.run(page, options={"runOnly": {"type": "tag", "values": WCAG_22_AA}})
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / f"{name}.json").write_text(json.dumps(results.response, indent=2))
    violations = results.response["violations"]
    summary = [
        f"{v['id']} ({v['impact']}): {v['help']} -> "
        + ", ".join(n["target"][0] for n in v["nodes"][:3])
        for v in violations
    ]
    return summary


PAGES = [
    # (name, user or None, url)
    ("home-visitor", None, "/"),
    ("login", None, "/login"),
    ("equipment-list", STAFF, "/equipment/"),
    ("equipment-search-no-results", STAFF, "/equipment/?q=zzzz"),
    ("equipment-search-error", STAFF, "/equipment/?status=broken"),
    ("equipment-detail", STAFF, "/equipment/1"),
    ("equipment-add", ADMIN, "/equipment/new"),
    ("equipment-edit", ADMIN, "/equipment/1/edit"),
    ("faults-list-staff", STAFF, "/faults/"),
    ("faults-list-technician", TECHNICIAN, "/faults/?show=all"),
    ("fault-report-form", STAFF, "/faults/new"),
    ("maintenance-open", TECHNICIAN, "/maintenance/"),
    ("maintenance-overdue", TECHNICIAN, "/maintenance/?show=overdue"),
    ("maintenance-all", TECHNICIAN, "/maintenance/?show=all"),
    ("maintenance-new", TECHNICIAN, "/maintenance/new"),
    ("reports", TECHNICIAN, "/reports/"),
    ("reports-period-error", TECHNICIAN, "/reports/?days=0"),
    ("access-denied", STAFF, "/reports/"),
]


@pytest.mark.parametrize("name, user, url", PAGES, ids=[p[0] for p in PAGES])
def test_page_has_no_wcag_22_aa_violations(page, log_in, name, user, url):
    if user:
        log_in(user)
    page.goto(url)
    assert scan(page, name) == []


def test_form_with_errors_has_no_violations(page, log_in):
    log_in(STAFF)
    page.goto("/faults/new")
    page.get_by_test_id("fault-submit").click()
    expect(page.get_by_test_id("form-errors")).to_be_visible()
    assert scan(page, "fault-form-with-errors") == []


def test_equipment_form_with_errors_has_no_violations(page, log_in):
    log_in(ADMIN)
    page.goto("/equipment/new")
    page.get_by_test_id("equipment-submit").click()
    assert scan(page, "equipment-form-with-errors") == []


def test_success_message_page_has_no_violations(page, log_in):
    log_in(TECHNICIAN)
    page.goto("/maintenance/")
    page.locator("tr", has_text="Annual safety service").get_by_role(
        "button", name=re.compile("Update")).click()
    expect(page.get_by_test_id("flash-success")).to_be_visible()
    assert scan(page, "maintenance-after-update") == []


def test_narrow_screen_reflow_has_no_violations(page, log_in):
    """WCAG 1.4.10 Reflow: content works at 320 CSS px wide."""
    page.set_viewport_size({"width": 320, "height": 640})
    log_in(TECHNICIAN)
    page.goto("/maintenance/?show=all")
    assert scan(page, "maintenance-320px") == []


# --- keyboard checks (WCAG 2.1.1, 2.4.1, 2.4.3, 2.4.7, 2.4.11) ---------------

def focused(page):
    return page.evaluate(
        "() => { const e = document.activeElement;"
        " return e.getAttribute('data-testid') || e.id || e.textContent.trim(); }"
    )


def test_skip_link_is_first_and_moves_focus_to_main(page, log_in):
    log_in(STAFF)
    page.goto("/equipment/")
    page.keyboard.press("Tab")
    assert focused(page) == "Skip to main content"
    skip = page.get_by_role("link", name="Skip to main content")
    expect(skip).to_be_in_viewport()                     # visible when focused
    page.keyboard.press("Enter")
    # wait for the jump instead of reading the URL at once (see TD-B06)
    expect(page).to_have_url(re.compile(r"#main-content$"))


def test_focus_indicator_is_visible(page, log_in):
    log_in(STAFF)
    page.goto("/equipment/")
    page.get_by_label("Search", exact=True).focus()
    outline = page.get_by_label("Search", exact=True).evaluate(
        "el => getComputedStyle(el).outlineStyle + ' ' + getComputedStyle(el).outlineWidth"
    )
    assert outline.startswith("solid") and not outline.endswith(" 0px")


def test_report_a_fault_using_only_the_keyboard(page, log_in):
    log_in(STAFF)
    page.goto("/faults/new")
    page.get_by_label("Equipment").focus()
    page.keyboard.type("B")  # first item (BAL-001)
    page.keyboard.press("Tab")
    page.keyboard.type("Keyboard only report")
    page.keyboard.press("Tab")
    page.keyboard.type("Reported without using a mouse at all.")
    page.keyboard.press("Tab")                            # severity radio group
    page.keyboard.press("ArrowDown")                      # medium -> high
    page.keyboard.press("Tab")
    assert focused(page) == "fault-submit"
    page.keyboard.press("Enter")
    expect(page.get_by_test_id("flash-success")).to_contain_text("Equipment is now")


def test_error_summary_links_move_focus_to_the_field(page, log_in):
    log_in(STAFF)
    page.goto("/faults/new")
    page.get_by_test_id("fault-submit").click()
    page.get_by_role("link", name="Title is required.").focus()
    page.keyboard.press("Enter")
    expect(page.get_by_label("Title")).to_be_focused()


def test_tab_order_follows_visual_order_on_search_form(page, log_in):
    log_in(STAFF)
    page.goto("/equipment/")
    page.get_by_label("Search", exact=True).focus()
    order = []
    for _ in range(4):
        page.keyboard.press("Tab")
        order.append(focused(page))
    assert order == ["search-status", "search-location", "search-submit", "Clear"]


def test_maintenance_update_with_keyboard(page, log_in):
    log_in(TECHNICIAN)
    page.goto("/maintenance/?show=overdue")
    select = page.locator("tr", has_text="Annual safety service").get_by_label(
        re.compile("New status"))
    select.focus()
    select.select_option("in_progress")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(page.get_by_test_id("flash-success")).to_contain_text("in progress")


def test_focused_elements_are_not_hidden(page, log_in):
    """WCAG 2.4.11 Focus Not Obscured: every focusable element on the report
    page is at least partly inside the viewport when it receives focus."""
    log_in(TECHNICIAN)
    page.goto("/reports/")
    for _ in range(25):
        page.keyboard.press("Tab")
        box = page.evaluate(
            "() => { const r = document.activeElement.getBoundingClientRect();"
            " return [r.top, r.bottom, window.innerHeight]; }"
        )
        assert box[1] > 0 and box[0] < box[2]


@pytest.mark.parametrize("url", ["/maintenance/?show=all", "/faults/?show=all", "/equipment/",
                                 "/reports/"])
def test_320px_page_does_not_scroll_sideways_and_menu_stays_readable(page, log_in, url):
    """WCAG 1.4.10 Reflow. Defect DEF-B09: the menu ran off the dark header,
    leaving white links on a white page. axe only reports this as 'needs review'."""
    page.set_viewport_size({"width": 320, "height": 640})
    log_in(ADMIN)
    page.goto(url)
    assert page.evaluate("document.documentElement.scrollWidth") <= 320
    header = page.locator(".site-header").bounding_box()
    for name in ("nav-faults", "nav-maintenance", "nav-reports", "logout-button"):
        box = page.get_by_test_id(name).bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 320, name
        header_bottom = header["y"] + header["height"]
        assert header["y"] <= box["y"] and box["y"] + box["height"] <= header_bottom, name
