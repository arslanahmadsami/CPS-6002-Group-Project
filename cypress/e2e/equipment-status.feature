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
