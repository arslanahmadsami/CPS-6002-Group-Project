# Exploratory testing sessions

**Method:** session based exploratory testing. Each session has a charter (what to explore and why), a fixed time box, and notes written during the session, not afterwards. Charter format: "Explore *area* with *resources* to discover *information*". A finding that is a real defect is raised as a GitHub issue.

**Environment:** app run locally under waitress (`--connection-limit=200`) with fresh sample data (`flask --app app seed`), browser: Chrome 153 (headless), steps driven with Playwright so that every action and result could be recorded exactly, commit `9b763ab` (`main`, 9 December 2026). Times are UK time.

**Ideas used during the sessions:**

- Back button, refresh, and double-click on a submit button
- Two tabs: cancel a booking in one tab, then use it in the other, change a status in one tab, then use the old page in the other
- Boundaries: midnight, exactly 8 hours, today and far in the future, a very long purpose, non-English text and emoji
- Changed numbers and forms (F12): another person's booking, equipment that does not exist, a status that does not exist
- Each page as staff, technician, admin and logged out
- Messages: is each error clear, does it say how to fix the problem, is it next to the right field? Is there feedback after every action?
- Consistency: the same words for the same thing on every page

## Session 1: booking journey

| | |
|---|---|
| Charter | Explore the booking journey (new booking, my bookings, cancel) as staff and admin, with unusual inputs and navigation, to discover unexpected behaviour and unclear feedback |
| Date and start time | 10 December 2026, 00:03 |
| Time box | 50 minutes |
| Accounts | priya.shah@lab.example and tom.fischer@lab.example (staff), admin@lab.example (admin) |

### Notes

| Time | What I did | What happened | Thoughts and questions |
|---|---|---|---|
| 00:03 | Staff (Priya) booked PSU-001 tomorrow 10:00 to 11:00 | Booked, message "Booked PSU-001 on 11 Dec 2026 from 10:00 to 11:00." | Clear feedback with item, date and times |
| 00:03 | Double-clicked Book (OSC-001, 12:00 to 13:00) | Only one request reached the server, one booking saved | No duplicate booking |
| 00:03 | Pressed Back after the booking | Booking form shown again with the date still filled in | Did not submit again, it should hit the clash rule |
| 00:03 | Booked across midnight, 23:00 to 01:00 | Refused (400): "The end time must be after the start time." | The page already says bookings are same-day, so this is understandable |
| 00:03 | 8 hours on MIC-001, 09:00 to 17:00 | Refused: "MIC-001 is already booked from 09:00 to 11:00 on 11 Dec 2026." (sample data) | The clash message gives the exact times taken: helpful |
| 00:03 | Booked MIC-001 on 1 June 2099 | Accepted | No limit on how far ahead (EX-02) |
| 00:03 | Booked a date in 2020 | Refused: "The start time must be in the future." | |
| 00:03 | Purpose `<script>alert(1)</script> <b>bold</b>`, then opened My bookings | Shown as plain text, no script ran, nothing bold | Output is escaped: no stored XSS |
| 00:03 | Purpose of 150 emoji (150 characters) | Accepted and shown correctly | |
| 00:03 | Purpose of 201 characters | Refused: "The purpose must be at most 200 characters." | Matches R2.7 |
| 00:03 | Purpose of spaces only | Accepted, shown as blank | EX-03 |
| 00:03 | Left both times empty | Refused: "Enter a valid date, start time and end time." | |
| 00:03 | End time before start time, then looked at the form | Error at the top, equipment and purpose still filled in | Values kept, so nothing has to be typed again |
| 00:03 | Read the booking form and My bookings | "Cancel" on the form means "go back", "Cancel" in My bookings cancels a booking | EX-05 |
| 00:04 | Opened My bookings in two tabs, cancelled a booking in tab A, then pressed Cancel for it in tab B | Tab B: "This booking is already cancelled." | Old pages are handled safely |
| 00:04 | Looked at the response headers of My bookings | No `Cache-Control` header | EX-06 |
| 00:04 | Logged out, then pressed Back | Sent to the login page (`?next=/bookings/`), no booking data shown | Good in Chrome, see EX-06 for other browsers |
| 00:04 | As Tom, typed `/bookings/1/cancel` into the address bar | Plain "405 Method Not Allowed" page, without the site header or a way back | EX-01 |
| 00:04 | As Tom, changed his own cancel form with F12 to point at booking 1 (Priya's) and pressed Cancel | 403 "Access denied" page in the site's style, booking 1 still active afterwards | IDOR blocked (R2.6) |
| 00:04 | Sent a cancel for booking 99999 (form changed with F12) | 404 "Page not found" page in the site's style | |
| 00:04 | Admin opened Bookings | All users' bookings, with a "Booked by" column | Matches R2.8 |
| 00:06 | As Tom, booked today 00:01 to 00:30 (already past) | Refused: "The start time must be in the future." | |
| 00:06 | Booked today 23:00 to 23:59 | Accepted | |
| 00:06 | Purpose "Kalibrierung Müller 測試 калибровка" | Accepted and shown correctly in My bookings | Non-English text works |
| 00:06 | 9 hours on PRN-001 (08:00 to 17:00) | Refused: "A booking can be at most 8 hours long." | |
| 00:50| Read the order of My bookings ("Bookings, newest first") | The 2099 booking is at the top, cancelled and active bookings are mixed | EX-04 |

### Findings

| ID | Finding | Type (defect, usability, question) | Severity (High, Medium, Low) | Action (issue #, or no action and why) |
|---|---|---|---|---|
| EX-01 | Opening a cancel address directly (for example from the browser history) shows the server's plain "405 Method Not Allowed" page, with no site header and no link back. The app's own 403 and 404 pages are styled and offer "Go to the home page" | Usability (error pages not consistent) | Low | Raise an issue together with EX-07: add friendly 400 and 405 pages |
| EX-02 | Bookings far in the future are accepted (1 June 2099). R2 sets no limit on how far ahead a booking can be made, so one person could reserve equipment for years | Question (requirements gap) | Low | Recorded for the lab to decide, no change in this release |
| EX-03 | A purpose of only spaces is accepted and shown as blank | Usability | Low | No action: the purpose is optional |
| EX-04 | My bookings puts the furthest-future booking first and mixes cancelled with active bookings, so the next booking is not at the top | Usability | Low | Recorded for a later version (show upcoming active bookings first) |
| EX-05 | The word "Cancel" means two things: "go back" on the booking form, and "cancel this booking" in My bookings | Usability (consistency) | Low | Recorded, suggest "Back" on the form |
| EX-06 | Pages have no `Cache-Control` header. In Chrome, Back after logging out went to the login page and showed no data, but another browser could show a cached copy on a shared lab computer | Question (security, linked to R-05) | Low | Check in Edge, if a cached page appears, add `Cache-Control: no-store` to logged-in pages |

### Summary

- Time spent on the charter compared with side paths: all on the charter.
- Explored: creating bookings (boundaries, invalid and unusual input, double-click, Back), My bookings, cancelling (two tabs, other people's bookings, missing bookings), admin view.
- Not explored: very many bookings on one page, bookings made from a phone-sized screen, slow networks.
- Most important finding: no defects in the booking rules, the main issues are presentation (EX-01, EX-04, EX-05). The script tag in the purpose was shown as text, which confirms output escaping.

## Session 2: roles and equipment status

| | |
|---|---|
| Charter | Explore the equipment status page and page access as staff, technician, admin and logged out, using direct addresses and changed ids, to discover permission gaps and confusing feedback |
| Date and start time | 10 December 2026, 00:04 |
| Time box | 30 minutes|
| Accounts | priya.shah@lab.example (staff), sam.patel@lab.example (technician), admin@lab.example (admin), plus a new technician created in the session |

### Notes

| Time | What I did | What happened | Thoughts and questions |
|---|---|---|---|
| 01:00 | Logged out, opened `/status/`, `/users/` and `/users/new` | Each time sent to the login page with `?next=` | |
| 01:04 | Logged in from that page as the technician | Sent on to `/users/new`, which showed "Access denied" | `next` is followed, and the permission check still applies |
| 01:04 | While logged in, opened `/login` | Sent to the home page | |
| 01:04 | Staff opened Equipment status | Statuses listed, no change controls, menu: Home, Equipment status, Bookings | Matches R5.4 |
| 01:04 | Staff opened `/users/` | "Access denied" page in the site's style | |
| 01:04 | Technician opened Equipment status | 10 items, each with a dropdown of only the allowed changes (Available: Booked, Under maintenance, Out of service) | Matches R5.2 |
| 01:04 | Read the first row: BAL-001 "Available", although Priya had booked it for tomorrow | "Booked" status is not linked to real bookings | Known issue #12 (EX-10) |
| 01:04 | Opened a second tab, then changed BAL-001 to Out of service in the first | "BAL-001 is now out of service." | |
| 01:04 | In the second tab (old page), changed BAL-001 to Booked | "BAL-001 cannot change from out of service to booked." | The server re-checks old pages, the message names both states |
| 01:04 | Added an option "broken" to the dropdown with F12 and submitted | "'broken' is not a valid status." | |
| 01:04 | Pointed a status form at equipment 99999 | 404 page | |
| 01:04 | Technician opened `/users/` | "Access denied" | |
| 01:05 | As staff, added a status form with F12 without a CSRF token and submitted | Plain "Bad Request: The CSRF token is missing." page | EX-07 |
| 01:05 | Same again, with the token copied from the logout form | 403 "Access denied", BAL-001 stayed Out of service | Permission check works even with a valid token |
| 01:05 | Staff read the home page | "...inventory, bookings, fault reports and maintenance." | Only bookings and status exist (EX-08) |
| 01:05 | Staff opened Book equipment | BAL-001 no longer offered | Matches R2.5 |
| 01:05 | Staff opened My bookings | Two BAL-001 bookings still active | Known issue #11 (EX-09) |
| 1:06 | Admin added "Casey Wong", casey.wong@lab.example, technician | Created and listed | |
| 01:06 | Admin added CASEY.WONG@LAB.EXAMPLE again | "A user with this email already exists." next to Email | Email is not case-sensitive |
| 01:06 | Admin added a user with a 7-character password | "Password must be at least 8 characters." next to Password, password box emptied, name kept | |
| 01:06 | Logged in as Casey Wong | Welcome message, technician menu | |

### Findings

| ID | Finding | Type (defect, usability, question) | Severity (High, Medium, Low) | Action (issue #, or no action and why) |
|---|---|---|---|---|
| EX-07 | A form sent without its CSRF token gets the plain "Bad Request: The CSRF token is missing." page (same problem as EX-01). A real user would see a similar plain page if a form is left open longer than the token lifetime (Flask-WTF default: 1 hour, not waited for in this session) and would lose what they typed | Usability (error pages) | Low | Same issue as EX-01 |
| EX-08 | The home page says the system manages "inventory, bookings, fault reports and maintenance", but there are no pages for inventory, fault reports or maintenance (the database has `fault_reports` and `maintenance_tasks` tables filled with sample data, but no page shows or uses them) | Usability (misleading text), scope gap | Medium | Raise an issue: change the text to what the app does, the missing features are recorded in the release decision |
| EX-09 | After BAL-001 was set to Out of service, its bookings stayed active and nothing told the staff member | Defect (known) | Medium | Already issue #11 (R-25), accepted, confirmed still present |
| EX-10 | The status page shows "Available" for equipment that has bookings, "Booked" is a manual status, not linked to bookings | Defect (known) | Low | Already issue #12 (R-26), accepted, confirmed still present |

### Summary

- Time spent on the charter compared with side paths: mostly on the charter, the Add user checks were a short side path (admin page access).
- Explored: page access for all four roles, the status dropdown, old pages in a second tab, forms changed with F12, direct addresses, adding users.
- Not explored: what happens to an open session when an admin changes a user's role (not possible in the app), many users changing statuses at once.
- Most important finding: no permission gaps were found, every forced request was refused by the server. The home page text (EX-08) promises features that are not in the app.

## What exploratory testing added

The sessions found no defects in the rules that the scripted tests cover, which supports the automated results, but they found things the scripted tests never look at: plain server error pages (EX-01, EX-07), misleading home page text (EX-08), confusing wording and ordering (EX-04, EX-05) and a requirements gap (EX-02). They also confirmed that two known accepted issues (#11, #12) are still visible to users, and that old pages in a second tab are handled safely.
