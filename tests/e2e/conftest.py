"""Fixtures for the Playwright end-to-end and accessibility tests.

A real server runs in a background thread on a free port, using a SQLite
file in a temporary folder. Before each test the database is filled with the
same synthetic sample data as `flask --app app seed`, so every test starts
from a known state.

Run with:  pytest -m browser
(locally you can add --browser-channel chrome to use an installed Chrome)
"""

import threading

import pytest
from werkzeug.serving import make_server

from app import create_app
from app.extensions import db
from app.seed import seed_sample_data
from config import TestConfig

SEED_PASSWORD = "e2e-password-123"   # only exists in the temporary test database


@pytest.fixture(scope="session")
def live_app(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("e2e") / "e2e.db"

    class E2EConfig(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_path}"
        WTF_CSRF_ENABLED = True       # test the real forms, CSRF tokens included

    app = create_app(E2EConfig)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    app.config["LIVE_URL"] = f"http://127.0.0.1:{server.server_port}"
    yield app
    server.shutdown()


@pytest.fixture(scope="session")
def base_url(live_app):
    """pytest-playwright uses this for page.goto('/...')."""
    return live_app.config["LIVE_URL"]


@pytest.fixture(autouse=True)
def fresh_data(live_app):
    with live_app.app_context():
        db.drop_all()
        db.create_all()
        seed_sample_data(SEED_PASSWORD)
        db.session.remove()


@pytest.fixture
def log_in(page):
    def _log_in(email):
        page.goto("/login")
        page.get_by_label("Email").fill(email)
        page.get_by_label("Password").fill(SEED_PASSWORD)
        page.get_by_role("button", name="Log in").click()
        page.wait_for_selector('[data-testid="current-user"]')
    return _log_in


ADMIN = "admin@lab.example"
TECHNICIAN = "sam.patel@lab.example"
STAFF = "priya.shah@lab.example"
