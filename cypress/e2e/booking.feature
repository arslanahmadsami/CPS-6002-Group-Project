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
