# Laboratory Equipment and Maintenance Management System

[![CI](https://github.com/arslanahmadsami/CPS-6002-Group-Project/actions/workflows/ci.yml/badge.svg)](https://github.com/arslanahmadsami/CPS-6002-Group-Project/actions/workflows/ci.yml)

CPS6002 Software Testing and Quality Assurance, Assessment 2.

This web application is the **system under test** for our group's software
testing project. It manages laboratory equipment, bookings, fault reports and
maintenance for different types of users.

## Technology

- **Python 3.10 or newer**
- **Flask**: web framework
- **Flask-SQLAlchemy** and **SQLite**: database
- **Flask-Login**: logging in and out
- **Flask-WTF**: protection against cross-site request forgery (CSRF) on forms
- **pytest** and **pytest-cov**: automated tests and code coverage
- **ruff**: linter (checks code for errors and style problems)
- **GitHub Actions**: continuous integration (CI)

## Setup

### Windows (PowerShell or Command Prompt)

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
```

### macOS / Linux

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

Then open `.env` and:

- replace the `SECRET_KEY` value with a long random string
- set `SEED_PASSWORD` to a password of your choice for the sample users

## Create the database with sample data

```
flask --app app seed
```

This (re)creates the SQLite database in the `instance/` folder and fills it
with synthetic sample data: 5 users, 10 pieces of equipment, bookings, fault
reports and maintenance tasks. It lists the sample users' emails; they all use
the `SEED_PASSWORD` from your `.env`. Run it again at any time to reset the data.

To create empty tables instead: `flask --app app init-db`.

The tables are described in `docs/data-model.md`.

## Run the application

```
flask --app app run --debug
```

Open http://127.0.0.1:5000 in a browser. Press `Ctrl+C` to stop it.

## Log in

Run `flask --app app seed` first. Then log in with any sample user and the
`SEED_PASSWORD` from your `.env`:

| Email | Role |
|---|---|
| admin@lab.example | admin |
| sam.patel@lab.example | technician |
| jordan.lee@lab.example | technician |
| priya.shah@lab.example | staff |
| tom.fischer@lab.example | staff |

What each role can do is listed in `docs/requirements.md` (R6.2).

## Features so far

- **Log in / log out**, with a menu that depends on the user's role
- **Users** (admins): list users and add a user
- **Equipment status** (all logged-in users can view; admins and technicians can
  change): status changes follow the rules in `docs/requirements.md` (R5.2)
- **Bookings** (all logged-in users): book available equipment for up to 8 hours
  without clashing with other bookings, see and cancel your own bookings; admins
  see and can cancel all bookings (R2.1 to R2.8)
- **Audit trail and logs**: logins, failed logins, status changes, bookings,
  cancellations and new users are saved in the `audit_events` table (R8.1). Log
  lines are also written to `instance/app.log`, each with a request ID that is
  sent back in the `X-Request-ID` header. Emails typed at login are masked (R8.2).
- **Error pages** for 403, 404 and 500; the 500 page shows a reference (the
  request ID) instead of internal details.

After pulling changes that add tables or columns, run `flask --app app seed`
again to rebuild your local database.

## Run the tests

```
pytest
```

With a coverage report:

```
pytest --cov=app --cov-report=term-missing
```

## Run the linter

```
ruff check .
```

## End-to-end tests (Cypress with Cucumber)

The Gherkin scenarios in `cypress/e2e/*.feature` run in a real browser. Each
scenario starts with fresh sample data (the `seed` command), so scenarios do not
affect each other. Needs Node.js 20, 22 or 24.

1. Install once: `npm install` (downloads Cypress the first time).
2. In one terminal, with the virtual environment active, start the app:
   `python -m flask --app app run`
3. In a second terminal, also with the virtual environment active, run:
   - `npx cypress run --browser chrome` (or `--browser edge`)
   - or `npx cypress open` to watch the scenarios run step by step

A Cucumber HTML report is written to `cypress/reports/cucumber-report.html`.

## Performance tests (JMeter)

`perf/load-test.jmx` (10, 50 and 100 users opening the main pages) and
`perf/double-booking.jmx` (many users booking the same slot at the same moment)
run with Apache JMeter 5.6.3 against the app served by waitress. The method,
hypotheses, commands and results are in `docs/performance-test-plan.md`;
`perf/summarise_results.py` turns JMeter's result files into tables.

## Continuous integration

`.github/workflows/ci.yml` runs on every pull request into `main` and every
push to `main`:

1. **Lint**: `ruff check .`
2. **Tests**: `pytest` with coverage (runs only if linting passes)
3. **Security scans**: Bandit checks our code for common security problems and
   pip-audit checks our packages for known vulnerabilities (runs after linting)
4. **E2E tests**: the Gherkin scenarios run in Chrome with Cypress (runs after the tests pass)

Test results (`junit.xml`), coverage and security reports are saved as
downloadable artifacts on each run, under the repository's **Actions** tab.
The same scans can be run locally with `bandit -r app` and
`pip-audit -r requirements.txt`.

## Project structure

```
.github/workflows/   CI configuration (GitHub Actions)
app/                 application code
  __init__.py        application factory (create_app)
  extensions.py      Flask extensions (database, login manager, CSRF protection)
  models.py          database tables
  permissions.py     who can do what (one table of role permissions)
  auth.py            log in and log out
  users.py           user management (admins only)
  status.py          equipment status rules and status page
  booking.py         booking rules (clash checks) and booking pages
  errors.py          error pages (403, 404, 500)
  audit.py           audit trail and email masking
  logging_setup.py   request IDs and the log file
  seed.py            init-db and seed commands, synthetic sample data
  routes.py          general pages (home, health check)
  templates/         HTML templates
  static/            CSS
cypress/             end-to-end tests: .feature files (Gherkin) and step definitions
perf/                JMeter test plans and result helpers
tests/               automated tests
  conftest.py        shared test fixtures
  unit/              tests of single rules (functions)
  integration/       tests through the web pages
docs/                requirements, data model, AI use log, test design and evidence
config.py            settings, read from environment variables
ruff.toml            linter settings
```

## Data and secrets

The repository contains no passwords, API keys or personal data. Local
settings go in `.env`, which is git-ignored. All test data is synthetic.

## Use of AI

Parts of this application were generated with AI assistance (Claude, by
Anthropic) and then reviewed, tested and changed by the group. Details of what
was generated and what we changed are recorded in `docs/ai-use-log.md`.
