"""Equipment status pages (R5.3, R5.4, R8.1), TC-S-18 to TC-S-22 and TC-K-03."""

from app.extensions import db
from app.models import AuditEvent, Equipment


def status_of(item):
    return db.session.get(Equipment, item.id).status


def test_tc_s_18_staff_cannot_change_status(client, users, equipment, login):
    item = equipment["available"]
    login("staff@test.example")

    response = client.post(f"/status/{item.id}", data={"status": "under_maintenance"})

    assert response.status_code == 403
    assert status_of(item) == "available"


def test_tc_s_19_technician_changes_status(client, users, equipment, login):
    item = equipment["available"]
    login("technician@test.example")

    response = client.post(
        f"/status/{item.id}", data={"status": "under_maintenance"}, follow_redirects=True
    )

    assert b"TEST-001 is now under maintenance." in response.data
    assert status_of(item) == "under_maintenance"


def test_tc_s_20_logged_out_user_cannot_change_status(client, equipment):
    item = equipment["available"]

    response = client.post(f"/status/{item.id}", data={"status": "under_maintenance"})

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/login")
    assert status_of(item) == "available"


def test_tc_s_21_unknown_equipment_returns_404(client, users, login):
    login("technician@test.example")

    response = client.post("/status/9999", data={"status": "available"})

    assert response.status_code == 404


def test_tc_s_22_staff_see_statuses_without_controls(client, users, equipment, login):
    login("staff@test.example")

    response = client.get("/status/")

    assert response.status_code == 200
    assert b"TEST-001" in response.data
    assert b'name="status"' not in response.data


# Regression test for #10
def test_tc_k_03_status_change_is_recorded_in_audit_trail(client, users, equipment, login):
    login("technician@test.example")
    client.post(f"/status/{equipment['available'].id}", data={"status": "under_maintenance"})

    event = AuditEvent.query.filter_by(action="status_change").one()
    assert event.user.email == "technician@test.example"
    assert "TEST-001" in event.details
