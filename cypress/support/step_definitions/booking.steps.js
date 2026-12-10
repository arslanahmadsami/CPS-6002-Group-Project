// Steps for booking and cancelling equipment.

import { Given, Then, When } from "@badeball/cypress-cucumber-preprocessor";

const bookingsTable = "[data-testid=bookings-table]";
const bookingRow = (tag) => cy.contains(`${bookingsTable} tbody tr`, tag);

// Date in the browser's local time, as yyyy-mm-dd
function isoDate(daysFromToday) {
  const day = new Date();
  day.setDate(day.getDate() + daysFromToday);
  const pad = (number) => String(number).padStart(2, "0");
  return `${day.getFullYear()}-${pad(day.getMonth() + 1)}-${pad(day.getDate())}`;
}

function book(tag, daysFromToday, start, end) {
  cy.visit("/bookings/new");
  cy.contains("#equipment_id option", tag).then(($option) => {
    cy.get("#equipment_id").select($option.val());
  });
  cy.get("#date").type(isoDate(daysFromToday));
  cy.get("#start_time").type(start);
  cy.get("#end_time").type(end);
  cy.get("#create-booking-submit").click();
}

// Preconditions come from the sample data; these steps check that they hold
function expectBooking(tag, daysFromToday, start, end, status) {
  cy.task("findBooking", { assetTag: tag }).then((booking) => {
    expect(booking, `booking for ${tag}`).to.include({
      date: isoDate(daysFromToday),
      start,
      end,
      status,
    });
  });
}

Given("{word} is booked tomorrow from {word} to {word}", (tag, start, end) => {
  expectBooking(tag, 1, start, end, "active");
});

Given("{word} has a cancelled booking in {int} days from {word} to {word}", (tag, days, start, end) => {
  expectBooking(tag, days, start, end, "cancelled");
});

Given("I have a booking for {word}", (tag) => {
  cy.visit("/bookings/");
  cy.get(bookingsTable).should("contain", tag);
});

Given("I am on the Bookings page", () => {
  cy.visit("/bookings/");
});

When("I open the Book equipment page", () => {
  cy.visit("/bookings/new");
});

When("I book {word} tomorrow from {word} to {word}", (tag, start, end) => {
  book(tag, 1, start, end);
});

When("I book {word} yesterday from {word} to {word}", (tag, start, end) => {
  book(tag, -1, start, end);
});

When("I book {word} in {int} days from {word} to {word}", (tag, days, start, end) => {
  book(tag, days, start, end);
});

When("I cancel my booking for {word}", (tag) => {
  cy.visit("/bookings/");
  bookingRow(tag).find("button").contains("Cancel").click();
});

When("I cancel the booking for {word} made by {string}", (tag, userName) => {
  cy.visit("/bookings/");
  cy.task("findBooking", { assetTag: tag, userName }).then((booking) => {
    cy.get(`[data-testid="cancel-booking-${booking.id}"]`).click();
  });
});

// The real form keeps its CSRF token, so only the ownership check can refuse it
When(
  "I point the cancel form for my {word} booking at the {word} booking made by {string} and submit it",
  (myTag, otherTag, userName) => {
    cy.task("findBooking", { assetTag: otherTag, userName }).then((other) => {
      bookingRow(myTag)
        .find("form")
        .invoke("attr", "action", `/bookings/${other.id}/cancel`)
        .find("button")
        .click();
    });
  },
);

Then("the booking is {word}", (result) => {
  if (result === "accepted") {
    cy.get(".flash").should("contain", "Booked");
  } else {
    cy.get("[data-testid=booking-errors]").should("be.visible");
  }
});

Then("{string} is not in the equipment list", (tag) => {
  cy.get("#equipment_id").should("not.contain", tag);
});

Then("the booking for {word} shows {string}", (tag, status) => {
  bookingRow(tag).should("contain", status);
});

Then("I see a booking for {string}", (tag) => {
  cy.get(bookingsTable).should("contain", tag);
});

Then("I do not see a booking for {string}", (tag) => {
  cy.get(bookingsTable).should("not.contain", tag);
});

Then("I do not see the {string} column", (column) => {
  cy.get(`${bookingsTable} thead`).should("not.contain", column);
});

Then("the {word} booking made by {string} is still active", (tag, userName) => {
  cy.task("findBooking", { assetTag: tag, userName }).its("status").should("eq", "active");
});
