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
