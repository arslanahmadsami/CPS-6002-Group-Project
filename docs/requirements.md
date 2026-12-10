# Requirements

Detailed requirements for the Laboratory Equipment and Maintenance Management
System, based on the eight areas in the assessment brief. Each requirement has
an ID so that risks and tests can refer to it (traceability).

Sections for booking (R2) and data management (R8) are added as those
features are built.

## R6 User roles and access

- R6.1 Users must log in with email and password to use any page except Home and Login.
- R6.2 There are three roles: admin, technician and staff. Permissions are in the table below.
- R6.3 A logged-in user without permission gets "403 Forbidden". A user who is not logged in is sent to the login page.
- R6.4 A wrong email or password shows the same message: "Invalid email or password".
- R6.5 Admins can add users. Name: required, at most 100 characters. Email: valid format, at most 120 characters, not already used. Role: admin, technician or staff. Password: at least 8 characters.
- R6.6 After 5 failed logins in a row for the same account, that account cannot log in for 15 minutes, even with the correct password. The login page shows "This account is temporarily locked. Try again later." A successful login resets the count. (Added after review finding: issue #7.)

| Action | Admin | Technician | Staff | Not logged in |
|---|---|---|---|---|
| View equipment | Yes | Yes | Yes | No |
| Add / edit / delete equipment | Yes | No | No | No |
| Change equipment status | Yes | Yes | No | No |
| Book equipment | Yes | Yes | Yes | No |
| Cancel own booking | Yes | Yes | Yes | No |
| Cancel someone else's booking | Yes | No | No | No |
| Report a fault | Yes | Yes | Yes | No |
| Manage maintenance tasks | Yes | Yes | No | No |
| View reports | Yes | Yes | No | No |
| Manage users | Yes | No | No | No |

In the code, this table is `PERMISSIONS` in `app/permissions.py`.

## R2 Equipment booking

- R2.1 Any logged-in user can book equipment.
- R2.2 The start must be in the future, and the end must be after the start.
- R2.3 A booking can be at most 8 hours long.
- R2.4 A booking must not overlap another active booking for the same equipment. Starting exactly when another ends is allowed.
- R2.5 Only equipment with status "available" or "booked" can be booked.
- R2.6 Users can cancel their own bookings; admins can cancel any booking. Cancelled bookings no longer block that time.
- R2.7 A booking starts and ends on the same day. The purpose is optional and at most 200 characters.
- R2.8 Admins see all bookings; technicians and staff see only their own.

## R5 Equipment status

- R5.1 Statuses: available, booked, under_maintenance, out_of_service.
- R5.2 Allowed changes:
  - available to booked, under_maintenance or out_of_service
  - booked to available or under_maintenance
  - under_maintenance to available or out_of_service
  - out_of_service to under_maintenance
- R5.3 Any other change, including to the same status, is rejected with a message.
- R5.4 Only admins and technicians can change status.

## R8 Data management (security and audit)

- R8.1 Status changes, bookings, cancellations, user creation and logins are recorded in a lasting audit trail showing who did what and when. (Added after review finding)
- R8.2 Logs must not contain the full email address or password typed at login. (Added after review finding)

## R1 Equipment inventory and search

## R3 Fault reporting

- R3.1 Any logged-in user can report a fault on any equipment and see the list of faults.
- R3.2 Equipment: required, must exist. Title: 5 to 120 characters. Description: 10 to 1000 characters. Severity: low, medium, high or critical. Leading and trailing spaces are ignored.
- R3.3 A report is refused if the same equipment already has an unresolved fault with the same title (ignoring upper/lower case).
- R3.4 What happens when a fault is accepted (decision table, see `docs/testing/member-b-test-design.md`):
  - low or medium: fault saved; equipment status and maintenance unchanged;
  - high: equipment that is available or booked goes under maintenance; a maintenance task due in 2 days is created;
  - critical: available or under-maintenance equipment goes out of service; booked equipment goes under maintenance (R5.2 does not allow booked to out of service); a maintenance task due today is created;
  - equipment already out of service (or, for high, under maintenance) keeps its status, but the task is still created.
- R3.5 A new fault has status "open".
- R3.6 Admins and technicians can change a fault's status: open to in progress or resolved; in progress to resolved. Resolved is final. Resolving records the time.
- R3.7 By default the list shows unresolved faults; "All" also shows resolved ones.


## R4 Maintenance scheduling and overdue detection

- R4.1 Admins and technicians can list and schedule maintenance tasks.
- R4.2 Equipment: required, must exist. Task description: 5 to 200 characters. Technician: optional, must be a technician or admin.
- R4.3 Due date: a real date in the form YYYY-MM-DD, from today up to 365 days ahead (both included).
- R4.4 A new task has status "scheduled".
- R4.5 A task is overdue when it is scheduled or in progress and its due date is before today. A task due today is not overdue. Completed and cancelled tasks are never overdue. Days overdue = today minus due date.
- R4.6 Task status changes: scheduled to in progress, completed or cancelled; in progress to completed or cancelled. Completed and cancelled are final. Completing records the time.
- R4.7 Starting a task on available or booked equipment puts it under maintenance. Completing the last open task on equipment that is under maintenance makes it available again.
- R4.8 The list shows open tasks by default, with filters for overdue and all, a count of overdue tasks, and the number of days each overdue task is late.


## R7 Reporting

- R7.1 Admins and technicians can view the report; staff get 403.
- R7.2 The report shows: equipment count by status, total and percentage in service (available + booked); unresolved faults by severity and total; maintenance tasks by status and total; overdue tasks with days overdue.
- R7.3 Period: a whole number of days from 1 to 365 (default 30). It covers the last N days including today. Anything else shows an error (HTTP 400) and the default period.
- R7.4 For the period: number of faults reported, number of tasks completed, and how many were completed on time (on or before the due date) or late.
- R7.5 The report can be downloaded as CSV with the same figures.
- R7.6 Each total equals the sum of its rows. Every status/severity is listed, including those with 0.