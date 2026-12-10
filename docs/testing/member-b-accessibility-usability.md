# Member B: accessibility and usability (Q3)

Target: WCAG 2.2 level AA. Pages: equipment list, search, details, add/edit;
fault list and form; maintenance list (open, overdue, all) and form; reports;
plus home, login and access denied.

## 1. Automated checks: axe-core

Tool: axe-core 4.14.1 through `axe-playwright-python`, run in Chrome by
`tests/e2e/test_accessibility.py`, with the rule tags `wcag2a`, `wcag2aa`,
`wcag21a`, `wcag21aa` and `wcag22aa`. Each scan's full JSON result is saved in
`reports/accessibility/` (run `pytest -m browser`).

22 scans: 18 pages in their normal state (as staff, technician or admin), two
forms after a failed submit (error summary shown), a page with a success message,
and the maintenance list at 320 px wide.

| Run | Violations | Notes |
|---|---|---|
| First run | 1 rule, 3 elements: `target-size` (SC 2.5.8), "serious" | Table dropdowns were 19 px high at 320 px (DEF-B02) |
| After fixes | **0 violations on all 22 scans** | 1 "needs review" item: `color-contrast` at 320 px, see below |

The "needs review" item led to a real defect that axe could not decide on by
itself: at 320 px the menu ran off the dark header, leaving white links on the
white page, so they could not be seen (DEF-B09, SC 1.4.10 Reflow and 1.4.3 Contrast).
It was found by looking at the screenshot, fixed in CSS, and is now covered by
`test_320px_page_does_not_scroll_sideways_and_menu_stays_readable` (4 pages).

Automated tools find only part of WCAG problems, so the keyboard checks and the
review below were also done.

## 2. Keyboard checks (automated with Playwright)

| Check | WCAG SC | Test | Result |
|---|---|---|---|
| "Skip to main content" is the first Tab stop, is visible when focused and jumps to the main content | 2.4.1 | `test_skip_link_is_first_and_moves_focus_to_main` | Pass |
| Focused fields show a visible 3 px outline | 2.4.7 | `test_focus_indicator_is_visible` | Pass |
| A fault can be reported from start to finish with the keyboard only (select, type, arrow keys for severity radios, Enter) | 2.1.1 | `test_report_a_fault_using_only_the_keyboard` | Pass |
| Links in the error summary move focus to the field with the error | 3.3.1, 2.4.3 | `test_error_summary_links_move_focus_to_the_field` | Pass |
| Tab order on the search form follows the visual order (search, status, location, Search, Clear) | 2.4.3 | `test_tab_order_follows_visual_order_on_search_form` | Pass |
| A maintenance task can be updated with the keyboard | 2.1.1 | `test_maintenance_update_with_keyboard` | Pass |
| Every focused element on the reports page is at least partly on screen | 2.4.11 (new in 2.2) | `test_focused_elements_are_not_hidden` | Pass |
| No sideways page scrolling at 320 px; menu stays inside the header | 1.4.10 | `test_320px_page_does_not_scroll_sideways_*` | Pass after DEF-B09 fix |

Other WCAG 2.2 points checked by reading the templates: form fields all have
visible labels and hints linked with `aria-describedby` (1.3.1, 3.3.2); errors are
given in text next to the field and in a summary with `role="alert"` (3.3.1);
entered values are kept after an error, so nothing has to be typed again (3.3.7
Redundant Entry); the severity radios are in a `fieldset` with a `legend`; status
is never shown by colour alone (overdue rows also say "Overdue by N days");
tables have captions and header cells; the "Update" buttons include hidden text
("Update task 3") so screen-reader users know which row they act on (2.4.6).

## 3. Usability review

Method: an expert walkthrough of the main tasks against Nielsen's 10 usability
heuristics, on the real pages (screenshots in `docs/evidence/screenshots/member-b-*.png`).
This is not a test with real users; section 4 gives a short script for one.

| # | Heuristic | Finding | Severity | Action |
|---|---|---|---|---|
| U1 | Error prevention | Status dropdowns defaulted to "Cancelled" (alphabetical), so one click on Update could cancel a task | Major | **Fixed** (DEF-B07): next workflow step is now the default |
| U2 | Error prevention | Deleting equipment has no "Are you sure?" step, and it also deletes the item's faults and maintenance history | Major | Open (DEF-B10): add a confirmation page that says what will be deleted |
| U3 | Visibility of system status | After a high or critical fault, the success message says the equipment status changed and that a task was scheduled | Good | Keep |
| U4 | Visibility of system status | Overdue banner with a count and a link on the maintenance page; each overdue row says by how many days | Good | Keep |
| U5 | Consistency and standards | Report period uses the browser's own error bubble; every other form uses the app's own messages | Minor | Open (DEF-B08) |
| U6 | Help users recognise and recover from errors | Error summary at the top with links to each field; messages say what is allowed ("5 to 120 characters") | Good | Keep |
| U7 | Match with the real world | Dates are shown as 2026-12-08; UK users may expect "8 Dec 2026" | Cosmetic | Open, low priority |
| U8 | Recognition rather than recall | "Report a fault" on an item's page pre-selects that item | Good | Keep |
| U9 | Flexibility and efficiency | Searching and filtering work together; the result count is shown; "Clear" resets them | Good | Keep |
| U10 | Aesthetic and minimalist design | On phones the maintenance table needs sideways scrolling to reach "Update" | Minor | Accepted (allowed for data tables under 1.4.10); a card layout would be better |

## 4. Short usability test script (for 3 to 5 classmates)

Ask each person to think aloud. Record time, success and comments.

1. As **staff** (priya.shah@lab.example): "Find the oscilloscopes in the Physics lab that are available."
2. "The first one's trigger is broken and it can't be used. Report it."
3. As **technician** (sam.patel@lab.example): "Which maintenance is late? Start work on it, then mark it done."
4. "How many faults are still unresolved? Download the figures for the last 7 days."

| Participant | Task 1 | Task 2 | Task 3 | Task 4 | Comments |
|---|---|---|---|---|---|
| P1 | | | | | |
| P2 | | | | | |
| P3 | | | | | |
