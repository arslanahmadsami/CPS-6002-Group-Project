// Steps for the Equipment status page.

import { Given, Then, When } from "@badeball/cypress-cucumber-preprocessor";

const select = (tag) => `[data-testid="status-select-${tag}"]`;
const changeButton = (tag) => `[data-testid="status-change-${tag}"]`;

Given("I am on the Equipment status page", () => {
  cy.visit("/status/");
});

When("I change {string} to {string}", (tag, label) => {
  cy.get(select(tag)).select(label);
  cy.get(changeButton(tag)).click();
});

// Same as editing the dropdown with the browser's developer tools
When("I change the status sent for {string} to {string} and submit it", (tag, value) => {
  cy.get(select(tag))
    .then(($select) => {
      $select.append(`<option value="${value}">${value}</option>`);
    })
    .select(value);
  cy.get(changeButton(tag)).click();
});

Then("the status of {string} is {string}", (tag, label) => {
  cy.get(`[data-testid="status-${tag}"]`).should("have.text", label);
});

Then("the only status offered for {string} is {string}", (tag, label) => {
  cy.get(`${select(tag)} option`).should("have.length", 1).and("have.text", label);
});

Then("I see the status of {string}", (tag) => {
  cy.get(`[data-testid="status-${tag}"]`).should("be.visible");
});

Then("I see no status change controls", () => {
  cy.get("select[name=status]").should("not.exist");
});
