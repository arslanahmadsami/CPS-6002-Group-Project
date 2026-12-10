# Accessibility and usability check (booking, status and user pages)

**Standard:** WCAG 2.2, level AA.
**Tools:** Lighthouse 12.8.2 (Accessibility category, desktop settings), keyboard-only check, 200% zoom, review of error messages. Browser: Chrome 153 (headless), driven with Playwright, app at commit `9b763ab` with sample data.
**Pages:** `/login`, `/bookings/new`, `/bookings/`, `/status/`, `/users/new` (admin only).
**Date:** 10 December 2026.
**Limitations:** automated tools find only some accessibility problems (they cannot judge, for example, whether a label makes sense), so the manual checks matter as much as the score. No screen reader was used, only one browser engine (Chromium) was used.

**Severity:** High = blocks a task, Medium = makes a task hard, Low = minor or cosmetic.

## 1. Lighthouse

Reports: `docs/evidence/step17-lighthouse-<page>.html` (open in a browser).

| Page | Logged in as | Accessibility score | Failed audits (what and where) | WCAG criterion | Severity |
|---|---|---|---|---|---|
| `/login` | (not logged in) | 100 | None | | |
| `/bookings/new` | staff | 100 | None | | |
| `/bookings/` | staff | 100 | None | | |
| `/status/` | technician | 100 | None | | |
| `/users/new` | admin | 100 | None | | |

Lighthouse also lists 10 "items to check manually" (for example logical tab order, focus not trapped, visual order matching the code order). These are covered by the keyboard check below. A score of 100 means no automatically detectable problem was found, not that the pages are fully accessible.

## 2. Keyboard only

WCAG 2.1.1 Keyboard, 2.4.3 Focus Order, 2.4.7 Focus Visible, 2.4.11 Focus Not Obscured.
Task: log in, make a booking, cancel it and log out using only Tab, Shift+Tab, Enter, Space and the arrow keys.

| Step | Done with the keyboard only? | Can you always see where the focus is? | Logical order? | Notes |
|---|---|---|---|---|
| Log in | Yes | Yes: 3 px yellow outline on every element, including the "Skip to main content" link, which is the first stop and is visible when focused | Yes: Skip link, Home, Log in, Email, Password, Log in button | Enter on the button logs in |
| Open "New booking" | Yes | Yes | Yes: Skip link, then the menu (Home, Equipment status, Bookings, Log out), then the page | Enter on "Bookings", then Tab to "Book equipment" and Enter |
| Fill in the form and submit | Yes | Yes, also on the dropdown and the date and time fields | Yes: Equipment, Date, Start time, End time, Purpose, Book, Cancel | Equipment chosen with the arrow keys, date and times typed. In Chrome, Tab also moves between the hour and minute parts of a time field, so more Tab presses are needed (browser behaviour, not the app) |
| Submit an end time before the start time: can you find the error? | Yes | Yes | Yes | The page reloads with the focus at the top, the error box is the first thing under the heading and has `role="alert"`, so screen readers announce it. The fields themselves are not marked (A11Y-01). 15 Tab presses back to End time without the skip link |
| Cancel the booking | Yes | Yes (outline on the Cancel button) | Yes | 7 Tab presses from the top of My bookings to the first Cancel button, Enter cancels and shows "Booking for OSC-001 cancelled." |
| Log out | Yes | Yes (see `step17-keyboard-focus.png`) | Yes | Enter on "Log out" shows "You have been logged out." |

## 3. Zoom to 200%

WCAG 1.4.4 Resize Text. Checked with a page width of 640 px, which is what a 1280 px wide window shows at 200%.

| Page | Everything readable, nothing cut off or overlapping? | Notes |
|---|---|---|
| `/login` | Yes | No sideways scrolling |
| `/bookings/new` | Yes | No sideways scrolling, the form stays in one column |
| `/status/` | Yes, apart from the header (A11Y-02) | The table fits (603 px) with no sideways scrolling, the dropdowns and Change buttons stay usable (`step17-zoom200-status.png`) |
| `/bookings/` | Yes, apart from the header (A11Y-02) | Long purposes wrap inside their cell (`step17-zoom200-bookings.png`) |

## 4. Error messages and feedback

WCAG 3.3.1 Error Identification, 3.3.3 Error Suggestion, usability: clear feedback after every action.

| Situation | Message shown (copy it) | Clear, and says how to fix it? | Shown next to the right field? |
|---|---|---|---|
| Booking that clashes with another | "The booking could not be made: MIC-001 is already booked from 09:00 to 11:00 on 11 Dec 2026." | Yes: says which times are taken, so another time can be chosen | No: in a box at the top of the form (A11Y-01) |
| End time before start time | "The booking could not be made: The end time must be after the start time." | Yes | No: box at the top (A11Y-01) |
| Booking longer than 8 hours | "The booking could not be made: A booking can be at most 8 hours long." | Yes | No: box at the top (A11Y-01) |
| Wrong password | "Invalid email or password" | Yes, it does not say which one is wrong, on purpose (R6.4). The email stays filled in, the password is cleared | Above the form, with `role="alert"` |
| Account locked | "This account is temporarily locked. Try again later." | Partly: it does not say how long to wait (A11Y-03) | Above the form |
| Staff opens `/users/` | "Access denied. Your account does not have permission to view this page." with a "Go to the home page" link | Yes | Not a field error, a full page in the site's style |
| Status change that is not allowed | "BAL-001 cannot change from out of service to booked." | Yes: names both statuses, the dropdown only offers allowed changes | At the top of the status page, not next to the row |
| Add user: email already used, password too short | "A user with this email already exists." / "Password must be at least 8 characters." | Yes | Yes: under each field (`step17-add-user-errors.png`) |
| Successful actions (booking, cancel, status change, logout) | For example "Booked PSU-001 on 11 Dec 2026 from 10:00 to 11:00." | Yes: every action tested gave a confirmation | Green box at the top |

## Findings and actions

| ID | Finding | WCAG criterion or usability heuristic | Severity | Action (issue #, or accepted and why) |
|---|---|---|---|---|
| A11Y-01 | Booking form errors are listed in a box at the top (announced by screen readers through `role="alert"`), but the fields are not marked as invalid (`aria-invalid`) or linked to their message. The Add user form, by contrast, shows each error under its field | 3.3.1 met (the error is described in text), consistency between forms | Low | Recorded, suggest showing each booking error next to its field and marking the field |
| A11Y-02 | At 200% zoom the header items touch: "Bookings" runs into the user name ("BookingsDr Priya Shah") | 1.4.4 met (all text readable), layout | Low | Recorded, add spacing between the menu and the account area |
| A11Y-03 | The locked-account message does not say how long to wait (the lock lasts 15 minutes) | Usability: help users recover from errors | Low | Recorded, optional wording "Try again in 15 minutes." (it would not reveal more than the message already does, see R-33) |
| A11Y-04 | The server's own 400 and 405 pages (see EX-01 and EX-07) have no site header, no skip link and no way back to the app | Usability: consistency and a way back to the app | Low | Same issue as EX-01 |

**Overall:** no High or Medium accessibility problems were found on the tested pages. All five pages scored 100 in Lighthouse, the full booking journey works with the keyboard only, with a clearly visible focus outline, and the pages stay readable at 200% zoom. The findings are small consistency and wording improvements.
