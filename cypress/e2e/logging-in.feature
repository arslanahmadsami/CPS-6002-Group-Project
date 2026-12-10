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

  # R6.6, regression check for #7
  Scenario: An account is locked after 5 failed logins
    Given I am on the login page
    When I log in as "priya.shah@lab.example" with a wrong password 5 times
    And I log in as "priya.shah@lab.example" with the sample password
    Then I see the error "This account is temporarily locked. Try again later."
    And I am still logged out
