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
