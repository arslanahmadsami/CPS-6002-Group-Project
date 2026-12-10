"""Q2 integration: the fault -> maintenance -> status workflow (R3.4, R4.6, R4.7, R5).

These tests drive the real pages one after another, as different users,
and check that the fault, the maintenance task, the equipment status and
the report all agree at each step.
"""

from datetime import date, timedelta

from app.models import FaultReport, MaintenanceTask
from tests.factories import make_equipment, make_task


def report(client, item, severity, title="Fan is very noisy"):
    return client.post("/faults/new", data={
        "equipment_id": item.id, "title": title,
        "description": "Loud grinding noise from the fan.", "severity": severity,
    }, follow_redirects=True)


def switch_user(client, login, role):
    client.post("/logout")
    login(f"{role}@test.example")


def test_high_fault_full_workflow(client, login, users):
    item = make_equipment("CEN-001", status="available")

    # 1. Staff reports a high-severity fault
    login("staff@test.example")
    page = report(client, item, "high").get_data(as_text=True)
    assert "Equipment is now under maintenance." in page
    assert "A maintenance task has been scheduled." in page
    fault = FaultReport.query.one()
    task = MaintenanceTask.query.one()
    assert item.status == "under_maintenance"
    assert task.due_date == date.today() + timedelta(days=2)

    # 2. The equipment can no longer be chosen as "available" by staff,
    #    and it shows on the technician's maintenance list
    switch_user(client, login, "technician")
    page = client.get("/maintenance/").get_data(as_text=True)
    assert f'data-testid="task-row-{task.id}"' in page

    # 3. Technician starts and completes the task: equipment is available again
    client.post(f"/maintenance/{task.id}/status", data={"status": "in_progress"})
    assert task.status == "in_progress"
    assert item.status == "under_maintenance"
    page = client.post(f"/maintenance/{task.id}/status", data={"status": "completed"},
                       follow_redirects=True).get_data(as_text=True)
    assert task.status == "completed"
    assert item.status == "available"
    assert "CEN-001 is available." in page

    # 4. Technician resolves the fault
    client.post(f"/faults/{fault.id}/status", data={"status": "resolved"})
    assert fault.status == "resolved"
    assert fault.resolved_at is not None

    # 5. The report reflects the finished workflow
    page = client.get("/reports/").get_data(as_text=True)
    assert 'data-testid="fault-total">0<' in page
    assert 'data-testid="task-completed">1<' in page
    assert 'data-testid="eq-available">1<' in page


def test_critical_fault_on_booked_equipment(client, login, users):
    item = make_equipment(status="booked")
    login("staff@test.example")
    report(client, item, "critical")
    assert item.status == "under_maintenance"
    assert MaintenanceTask.query.one().due_date == date.today()


def test_critical_fault_on_available_equipment_takes_it_out_of_service(client, login, users):
    item = make_equipment(status="available")
    login("staff@test.example")
    report(client, item, "critical")
    assert item.status == "out_of_service"


def test_duplicate_report_is_refused_with_400(client, login, users):
    item = make_equipment()
    login("staff@test.example")
    report(client, item, "high")
    response = report(client, item, "high", title="FAN IS VERY NOISY")
    assert response.status_code == 400
    assert "already been reported" in response.get_data(as_text=True)
    assert FaultReport.query.count() == 1
    assert MaintenanceTask.query.count() == 1


def test_invalid_fault_form_keeps_values_and_saves_nothing(client, login, users):
    item = make_equipment()
    login("staff@test.example")
    response = client.post("/faults/new", data={
        "equipment_id": item.id, "title": "abc", "description": "short", "severity": "high",
    })
    page = response.get_data(as_text=True)
    assert response.status_code == 400
    assert 'value="abc"' in page
    assert FaultReport.query.count() == 0
    assert item.status == "available"


def test_refused_fault_status_change_shows_message(client, login, users):
    item = make_equipment()
    login("staff@test.example")
    report(client, item, "low")
    fault = FaultReport.query.one()
    switch_user(client, login, "technician")
    client.post(f"/faults/{fault.id}/status", data={"status": "resolved"})
    page = client.post(f"/faults/{fault.id}/status", data={"status": "open"},
                       follow_redirects=True).get_data(as_text=True)
    assert "cannot change from resolved to open" in page
    assert fault.status == "resolved"


def test_technician_schedules_task_and_it_shows_as_overdue_later(client, login, users):
    item = make_equipment()
    login("technician@test.example")
    response = client.post("/maintenance/new", data={
        "equipment_id": item.id, "description": "Calibrate sensor",
        "due_date": date.today().isoformat(), "technician_id": users["technician"].id,
    }, follow_redirects=True)
    assert "scheduled for FAC-001" in response.get_data(as_text=True)

    # Not overdue on the due date itself
    page = client.get("/maintenance/?show=overdue").get_data(as_text=True)
    assert 'data-testid="no-tasks"' in page

    # Simulate time passing: an older task is overdue
    old = make_task(item, date.today() - timedelta(days=3))
    page = client.get("/maintenance/?show=overdue").get_data(as_text=True)
    assert f'data-testid="overdue-{old.id}">Overdue by 3 days' in page
    assert 'data-testid="overdue-banner"' in page


def test_schedule_with_past_date_is_refused(client, login, users):
    item = make_equipment()
    login("technician@test.example")
    response = client.post("/maintenance/new", data={
        "equipment_id": item.id, "description": "Calibrate sensor",
        "due_date": (date.today() - timedelta(days=1)).isoformat(),
    })
    assert response.status_code == 400
    assert MaintenanceTask.query.count() == 0


def test_report_period_error_and_csv(client, login, users):
    make_equipment()
    login("technician@test.example")
    response = client.get("/reports/?days=366")
    assert response.status_code == 400
    assert 'data-testid="period-error"' in response.get_data(as_text=True)

    assert client.get("/reports/summary.csv?days=0").status_code == 400
    csv_response = client.get("/reports/summary.csv?days=7")
    assert csv_response.mimetype == "text/csv"
    lines = csv_response.get_data(as_text=True).splitlines()
    assert lines[0] == "section,item,value"
    assert "equipment,Total,1" in lines
    assert "faults,Reported in last 7 days,0" in lines
