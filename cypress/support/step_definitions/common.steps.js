// Shared steps: logging in and out, pages, menu and messages.

import { Before, Given, Then, When } from "@badeball/cypress-cucumber-preprocessor";

Before(() => {
  cy.task("resetDatabase");
});

function samplePassword() {
  const password = Cypress.env("SEED_PASSWORD");
  expect(password, "SEED_PASSWORD (from .env)").to.be.a("string").and.not.be.empty;
  return password;
}

// Fills in the login form on the current page
function submitLogin(email, password) {
  cy.get("#email").clear().type(email);
  cy.get("#password").clear().type(password, { log: false });
  cy.get("#login-submit").click();
}

Given("I am on the login page", () => {
  cy.visit("/login");
});

Given("I am logged in as {string}", (email) => {
  cy.visit("/login");
  submitLogin(email, samplePassword());
  cy.get("[data-testid=current-user]").should("exist");
});

Given("I am not logged in", () => {
  cy.clearCookies();
});

When("I log in as {string} with the sample password", (email) => {
  submitLogin(email, samplePassword());
});

When("I log in as {string} with password {string}", (email, password) => {
  submitLogin(email, password);
});

When("I log in as {string} with a wrong password {int} times", (email, times) => {
  for (let attempt = 0; attempt < times; attempt += 1) {
    submitLogin(email, "wrong-password");
  }
});

When("I log out", () => {
  cy.get("[data-testid=logout-button]").click();
});

When("I go to {string}", (path) => {
  cy.visit(path, { failOnStatusCode: false });
});

When("I open {string} from the menu", (link) => {
  cy.get("nav").contains("a", link).click();
});

Then("I see {string}", (text) => {
  cy.contains(text).should("be.visible");
});

Then("I see the heading {string}", (text) => {
  cy.contains("h1", text).should("be.visible");
});

Then("I see the message {string}", (text) => {
  cy.get(".flash").should("contain", text);
});

Then("I see the error {string}", (text) => {
  // Login and booking errors use role="alert"; refused changes are error messages at the top
  cy.contains("[role=alert], .flash-error", text).should("be.visible");
});

Then("the menu shows {string}", (link) => {
  cy.get("nav").contains("a", link).should("be.visible");
});

Then("I am sent to the login page", () => {
  cy.location("pathname").should("eq", "/login");
});

Then("I am still logged out", () => {
  cy.get("[data-testid=current-user]").should("not.exist");
  cy.get("[data-testid=nav-login]").should("be.visible");
});

Then("going to {string} sends me to the login page", (path) => {
  cy.visit(path);
  cy.location("pathname").should("eq", "/login");
});
