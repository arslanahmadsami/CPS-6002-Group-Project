// Steps for the Users pages (admin only).

import { Then, When } from "@badeball/cypress-cucumber-preprocessor";

When(
  "I add a user named {string} with email {string}, role {string} and a valid password",
  (name, email, role) => {
    cy.visit("/users/new");
    cy.get("#name").type(name);
    cy.get("#email").type(email);
    cy.get("#role").select(role);
    cy.get("#password").type("valid-pass-123", { log: false });
    cy.get("#create-user-submit").click();
  },
);

Then("I see {string} in the users table", (text) => {
  cy.get("[data-testid=users-table]").should("contain", text);
});
