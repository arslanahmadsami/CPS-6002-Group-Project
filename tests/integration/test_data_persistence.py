"""Q2 integration: data persistence.

Uses a real SQLite file (not the in-memory database) and two separate app
instances, as if the server had been restarted between the two halves.
"""

import pytest

from app import create_app
from app.extensions import db
from app.models import Equipment, FaultReport, MaintenanceTask, User
from app.reports import build_report
from app.seed import seed_sample_data
from config import TestConfig
from tests.conftest import TEST_PASSWORD


def file_config(path):
    class FileConfig(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{path}"
    return FileConfig


@pytest.fixture
def db_file(tmp_path):
    path = tmp_path / "persist.db"
    app = create_app(file_config(path))
    with app.app_context():
        db.create_all()
        user = User(name="Staff", email="staff@test.example", role="staff")
        user.set_password(TEST_PASSWORD)
        db.session.add(user)
        db.session.add(Equipment(asset_tag="OSC-001", name="Scope", location="Lab"))
        db.session.commit()
        db.engine.dispose()
    return path


def test_fault_report_survives_a_new_app_instance(db_file):
    first = create_app(file_config(db_file))
    client = first.test_client()
    client.post("/login", data={"email": "staff@test.example", "password": TEST_PASSWORD})
    with first.app_context():
        item_id = Equipment.query.one().id
    client.post("/faults/new", data={"equipment_id": item_id, "title": "Broken probe",
                                     "description": "Probe tip snapped off.",
                                     "severity": "high"})
    with first.app_context():
        db.engine.dispose()

    second = create_app(file_config(db_file))
    with second.app_context():
        fault = FaultReport.query.one()
        assert fault.title == "Broken probe"
        assert fault.reported_by.email == "staff@test.example"
        assert fault.equipment.status == "under_maintenance"
        assert MaintenanceTask.query.one().description == "Investigate fault: Broken probe"
        db.engine.dispose()


def test_failed_validation_leaves_the_file_unchanged(db_file):
    app = create_app(file_config(db_file))
    client = app.test_client()
    client.post("/login", data={"email": "staff@test.example", "password": TEST_PASSWORD})
    client.post("/faults/new", data={"equipment_id": "1", "title": "x", "description": "y",
                                     "severity": "high"})
    with app.app_context():
        assert FaultReport.query.count() == 0
        assert Equipment.query.one().status == "available"
        db.engine.dispose()


def test_seed_data_gives_the_documented_report_totals(app):
    """The seed data (README) loads and the report matches it."""
    from datetime import date
    seed_sample_data("seed-password-1")
    report = build_report(date.today())
    assert report["equipment_total"] == 10
    assert report["equipment_by_status"] == {
        "available": 7, "booked": 1, "under_maintenance": 1, "out_of_service": 1,
    }
    assert report["unresolved_total"] == 2
    assert report["tasks_total"] == 4
    assert report["overdue_total"] == 1
