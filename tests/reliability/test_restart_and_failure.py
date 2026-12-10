"""Q4 reliability: restart and failure tests against a real server process.

Each test starts the app with `flask run` in a separate process (like a real
deployment), using a SQLite file in a temporary folder, then kills, restarts
or breaks it on purpose and checks that:
- saved data survives a crash and restart,
- a database failure gives a clean error page (no stack trace, nothing half
  saved) instead of a crash,
- the app recovers by itself once the database is working again.
"""

import os
import re
import signal
import socket
import sqlite3
import subprocess
import sys
import time

import pytest
import requests

pytestmark = pytest.mark.reliability

PASSWORD = "reliability-pass-1"   # only used in the temporary test database
STAFF = "priya.shah@lab.example"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    """A `flask run` process that can be started, killed and restarted."""

    def __init__(self, db_path, secret_key="reliability-test-key"):
        self.port = free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        self.env = {**os.environ, "DATABASE_URL": f"sqlite:///{db_path}",
                    "SEED_PASSWORD": PASSWORD, "FLASK_DEBUG": "0",
                    "FLASK_SKIP_DOTENV": "1"}   # ignore a developer's local .env
        self.env.pop("SECRET_KEY", None)
        if secret_key:
            self.env["SECRET_KEY"] = secret_key
        self.process = None

    def flask(self, *args):
        return [sys.executable, "-m", "flask", "--app", "app", *args]

    def seed(self):
        subprocess.run(self.flask("seed"), env=self.env, check=True, capture_output=True)

    def start(self):
        self.process = subprocess.Popen(
            self.flask("run", "--port", str(self.port), "--no-reload"),
            env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        deadline = time.time() + 15
        while time.time() < deadline:
            try:
                if requests.get(self.url + "/health", timeout=1).ok:
                    return self
            except requests.ConnectionError:
                time.sleep(0.1)
        raise RuntimeError("server did not start")

    def kill(self):
        """Hard crash: SIGKILL gives the app no chance to clean up."""
        self.process.send_signal(signal.SIGKILL)
        self.process.wait(timeout=5)

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=5)


@pytest.fixture
def server(tmp_path):
    srv = Server(tmp_path / "lab.db")
    srv.seed()
    srv.start()
    yield srv
    srv.stop()


def csrf(session, url):
    return re.search(r'name="csrf_token" value="([^"]+)"', session.get(url).text).group(1)


def log_in(base, email=STAFF):
    session = requests.Session()
    token = csrf(session, base + "/login")
    response = session.post(base + "/login",
                            data={"email": email, "password": PASSWORD, "csrf_token": token})
    assert "Log out" in response.text
    return session


def equipment_id(db_path, tag):
    with sqlite3.connect(db_path) as conn:
        return conn.execute("SELECT id FROM equipment WHERE asset_tag=?", (tag,)).fetchone()[0]


def report_fault(session, base, item_id, title, severity="high", timeout=30, token=None):
    token = token or csrf(session, base + "/faults/new")
    return session.post(base + "/faults/new", timeout=timeout, data={
        "equipment_id": item_id, "title": title, "severity": severity,
        "description": "Created by the reliability tests.", "csrf_token": token,
    })


def count(db_path, sql, *args):
    with sqlite3.connect(db_path) as conn:
        return conn.execute(sql, args).fetchone()[0]


def test_saved_data_survives_a_crash_and_restart(server, tmp_path):
    db_path = tmp_path / "lab.db"
    session = log_in(server.url)
    item = equipment_id(db_path, "PSU-001")
    assert report_fault(session, server.url, item, "Output unstable").ok

    server.kill()                       # crash, not a clean shutdown
    with pytest.raises(requests.ConnectionError):
        requests.get(server.url + "/health", timeout=1)
    server.start()                      # same port, same database file

    # Same browser session still works (SECRET_KEY is fixed) and data is there
    page = session.get(server.url + "/faults/").text
    assert "Output unstable" in page
    detail = session.get(f"{server.url}/equipment/{item}").text
    assert "Under maintenance" in detail
    assert "Investigate fault: Output unstable" in detail


def test_without_a_fixed_secret_key_users_must_log_in_again_after_restart(tmp_path):
    """Documents config.py: a random SECRET_KEY per start logs everyone out."""
    srv = Server(tmp_path / "lab.db", secret_key=None)
    srv.seed()
    srv.start()
    try:
        session = log_in(srv.url)
        srv.kill()
        srv.start()
        response = session.get(srv.url + "/faults/", allow_redirects=False)
        assert response.status_code == 302 and "/login" in response.headers["Location"]
        # but the data is still there for a new login
        assert "Lamp flickering" in log_in(srv.url).get(srv.url + "/faults/").text
    finally:
        srv.stop()


def test_locked_database_fails_cleanly_and_recovers(server, tmp_path):
    """Another process holds a write lock (e.g. a backup) during a fault report."""
    db_path = tmp_path / "lab.db"
    session = log_in(server.url)
    item = equipment_id(db_path, "OSC-001")
    faults_before = count(db_path, "SELECT COUNT(*) FROM fault_reports")
    token = csrf(session, server.url + "/faults/new")   # form opened before the lock

    blocker = sqlite3.connect(db_path, timeout=1, isolation_level=None)
    blocker.execute("BEGIN EXCLUSIVE")
    try:
        started = time.time()
        response = report_fault(session, server.url, item, "Probe cable damaged", token=token)
        waited = time.time() - started
    finally:
        blocker.execute("ROLLBACK")
        blocker.close()

    assert response.status_code == 500
    assert "Something went wrong" in response.text
    assert "Traceback" not in response.text            # no internal details shown
    assert waited < 20                                 # fails in bounded time, no hang
    assert count(db_path, "SELECT COUNT(*) FROM fault_reports") == faults_before
    assert count(db_path, "SELECT COUNT(*) FROM maintenance_tasks "
                          "WHERE description LIKE 'Investigate fault: Probe%'") == 0
    assert count(db_path, "SELECT status FROM equipment WHERE id=?", item) == "available"

    # Lock released: the same request now works without restarting the server
    retry = report_fault(session, server.url, item, "Probe cable damaged")
    assert retry.ok and "reported for OSC-001" in retry.text


def test_broken_database_gives_503_and_error_page_then_recovers(server, tmp_path):
    """Simulate a damaged database by hiding a table, then repair it."""
    db_path = tmp_path / "lab.db"
    session = log_in(server.url)
    assert requests.get(server.url + "/health/ready").json() == {
        "status": "ok", "database": "ok"}

    with sqlite3.connect(db_path) as conn:
        conn.execute("ALTER TABLE equipment RENAME TO equipment_hidden")

    ready = requests.get(server.url + "/health/ready")
    assert ready.status_code == 503
    page = session.get(server.url + "/equipment/")
    assert page.status_code == 500
    assert "Something went wrong" in page.text and "Traceback" not in page.text
    assert requests.get(server.url + "/health").ok      # the process itself is alive

    with sqlite3.connect(db_path) as conn:
        conn.execute("ALTER TABLE equipment_hidden RENAME TO equipment")

    assert requests.get(server.url + "/health/ready").status_code == 200
    assert session.get(server.url + "/equipment/").status_code == 200


def test_repeated_restarts_do_not_lose_or_duplicate_data(server, tmp_path):
    db_path = tmp_path / "lab.db"
    item = equipment_id(db_path, "BAL-001")
    for n in range(3):
        session = log_in(server.url)
        assert report_fault(session, server.url, item, f"Restart check {n}", "low").ok
        server.kill()
        server.start()
    assert count(db_path, "SELECT COUNT(*) FROM fault_reports "
                          "WHERE title LIKE 'Restart check %'") == 3
