# BDD scenarios: roles, booking and status

**Version:** v1 (8 December 2026)


## Feature: Logging in (R6.1, R6.4, R6.6)

```gherkin
Feature: Logging in
  As a user of the lab equipment system
  I want to log in with my email and password
  So that I can use the features my role allows

  Scenario: A correct login shows a welcome message
    Given I am on the login page
    When I log in as "priya.shah@lab.example" with the sample password
    Then I see the message "Welcome, Dr Priya Shah"
    And the menu shows "Bookings"

  Scenario Outline: A failed login always shows the same message
    Given I am on the login page
    When I log in as "<email>" with password "<password>"
    Then I see the error "Invalid email or password"
    And I am still logged out

    Examples:
      | email                   | password       |
      | priya.shah@lab.example  | wrong-password |
      | nobody@lab.example      | wrong-password |

  Scenario: After logging in, the user returns to the page they asked for
    Given I am not logged in
    When I go to "/bookings/"
    And I log in as "priya.shah@lab.example" with the sample password
    Then I see the heading "My bookings"

  Scenario: Logging out ends the session
    Given I am logged in as "priya.shah@lab.example"
    When I log out
    Then I see the message "You have been logged out."
    And going to "/bookings/" sends me to the login page

  # R6.6: fails until the lockout fix (issue #7)
  # R6.6, regression check for #7
  Scenario: An account is locked after 5 failed logins
    Given I am on the login page
    When I log in as "priya.shah@lab.example" with a wrong password 5 times
    And I log in as "priya.shah@lab.example" with the sample password
    Then I see the error "This account is temporarily locked. Try again later."
    And I am still logged out
```

## Feature: Access by role (R6.2, R6.3, R6.5)

```gherkin
Feature: Access by role
  As an admin
  I want each role to see only the pages it is allowed to use
  So that staff cannot manage users or change equipment status

  Scenario: Staff are refused the Users page
    Given I am logged in as "priya.shah@lab.example"
    When I go to "/users/"
    Then I see "Access denied"

  Scenario: An admin can open the Users page
    Given I am logged in as "admin@lab.example"
    When I open "Users" from the menu
    Then I see the heading "Users"
    And I see "priya.shah@lab.example" in the users table

  Scenario: A logged-out user is sent to the login page
    Given I am not logged in
    When I go to "/bookings/"
    Then I am sent to the login page
    And I see "Please log in to see that page."

  Scenario: An admin adds a new user
    Given I am logged in as "admin@lab.example"
    When I add a user named "Dr Sam Green" with email "sam.green@lab.example", role "staff" and a valid password
    Then I see the message "User sam.green@lab.example created."
    And I see "sam.green@lab.example" in the users table
```

## Feature: Equipment status (R5.2 to R5.4)

```gherkin
Feature: Equipment status
  As a technician
  I want to change the status of equipment
  So that everyone can see what can be used

  Scenario: A technician changes the status of equipment
    Given I am logged in as "sam.patel@lab.example"
    And I am on the Equipment status page
    When I change "CEN-001" to "Under maintenance"
    Then I see the message "CEN-001 is now under maintenance"
    And the status of "CEN-001" is "Under maintenance"

  Scenario: Out-of-service equipment can only go to maintenance
    Given I am logged in as "sam.patel@lab.example"
    When I am on the Equipment status page
    Then the only status offered for "OSC-002" is "Under maintenance"

  Scenario: Staff can see statuses but cannot change them
    Given I am logged in as "priya.shah@lab.example"
    When I am on the Equipment status page
    Then I see the status of "MIC-001"
    And I see no status change controls

  # Same as editing the dropdown with F12: the server must re-check the rule
  Scenario: A tampered status change is refused by the server
    Given I am logged in as "sam.patel@lab.example"
    And I am on the Equipment status page
    When I change the status sent for "OSC-002" to "available" and submit it
    Then I see the error "OSC-002 cannot change from out of service to available."
    And the status of "OSC-002" is "Out of service"
```

## Feature: Equipment booking (R2.2 to R2.6)

```gherkin
Feature: Equipment booking
  As a member of academic staff
  I want to book lab equipment
  So that I can use it without clashing with other bookings

  Background:
    Given I am logged in as "priya.shah@lab.example"

  Scenario: A back-to-back booking is accepted
    Given MIC-001 is booked tomorrow from 09:00 to 11:00
    When I book MIC-001 tomorrow from 11:00 to 12:00
    Then I see the message "Booked MIC-001"

  Scenario: An overlapping booking is refused
    Given MIC-001 is booked tomorrow from 09:00 to 11:00
    When I book MIC-001 tomorrow from 10:30 to 11:30
    Then I see the error "already booked"

  Scenario Outline: Bookings can be at most 8 hours long
    When I book PSU-001 tomorrow from <start> to <end>
    Then the booking is <result>

    Examples:
      | start | end   | result   |
      | 09:00 | 17:00 | accepted |
      | 09:00 | 17:01 | refused  |

  Scenario: A booking in the past is refused
    When I book PSU-001 yesterday from 09:00 to 10:00
    Then I see the error "The start time must be in the future."

  Scenario: Equipment that cannot be used is not offered
    When I open the Book equipment page
    Then "MIC-002" is not in the equipment list
    And "OSC-002" is not in the equipment list

  Scenario: Equipment marked as booked can still be booked at a free time
    When I book SPEC-001 tomorrow from 14:00 to 15:00
    Then I see the message "Booked SPEC-001"

  Scenario: A cancelled booking does not block the time
    Given PRN-001 has a cancelled booking in 3 days from 13:00 to 17:00
    When I book PRN-001 in 3 days from 13:00 to 17:00
    Then I see the message "Booked PRN-001"
```

## Feature: Cancelling a booking (R2.6, R2.8)

```gherkin
Feature: Cancelling a booking
  As a member of academic staff
  I want to cancel my own bookings
  So that the equipment is free for others

  Scenario: A user cancels their own booking
    Given I am logged in as "priya.shah@lab.example"
    And I have a booking for OSC-001
    When I cancel my booking for OSC-001
    Then I see the message "Booking for OSC-001 cancelled"
    And the booking for OSC-001 shows "cancelled"

  Scenario: Staff only see their own bookings
    Given I am logged in as "priya.shah@lab.example"
    When I open "Bookings" from the menu
    Then I see the heading "My bookings"
    And I see a booking for "OSC-001"
    And I do not see a booking for "MIC-001"
    And I do not see the "Booked by" column

  Scenario: An admin cancels another user's booking
    Given I am logged in as "admin@lab.example"
    When I cancel the booking for MIC-001 made by "Dr Tom Fischer"
    Then I see the message "Booking for MIC-001 cancelled"

  # Uses a real form with its CSRF token, so CSRF protection does not hide the result
  Scenario: Staff cannot cancel another user's booking by changing the booking number
    Given I am logged in as "priya.shah@lab.example"
    And I am on the Bookings page
    When I point the cancel form for my OSC-001 booking at the MIC-001 booking made by "Dr Tom Fischer" and submit it
    Then I see "Access denied"
    And the MIC-001 booking made by "Dr Tom Fischer" is still active
```
