"""Q2 integration: list filters (R3.7, R4.8) and error handling in-process
(the same behaviour is tested against a real server in tests/reliability)."""

from unittest.mock import patch

from sqlalchemy.exc import OperationalError

from tests.factories import make_equipment, make_fault, make_task


def test_fault_list_hides_resolved_unless_all_is_chosen(client, login, users):
    item = make_equipment()
    make_fault(item, users["staff"], title="Still broken", status="open")
    make_fault(item, users["staff"], title="Already fixed", status="resolved")
    login("staff@test.example")

    default = client.get("/faults/").get_data(as_text=True)
    everything = client.get("/faults/?show=all").get_data(as_text=True)

    assert "Still broken" in default and "Already fixed" not in default
    assert "Still broken" in everything and "Already fixed" in everything


def test_maintenance_list_filters(client, login, users):
    from datetime import date, timedelta
    item = make_equipment()
    make_task(item, date.today() + timedelta(days=1), description="Open future task")
    make_task(item, date.today() - timedelta(days=1), description="Open late task")
    make_task(item, date.today() - timedelta(days=9), status="completed",
              description="Finished task")
    login("technician@test.example")

    open_page = client.get("/maintenance/").get_data(as_text=True)
    overdue = client.get("/maintenance/?show=overdue").get_data(as_text=True)
    everything = client.get("/maintenance/?show=all").get_data(as_text=True)

    assert "Open future task" in open_page and "Finished task" not in open_page
    assert "Open late task" in overdue and "Open future task" not in overdue
    assert all(t in everything for t in ("Open future task", "Open late task", "Finished task"))


def test_high_fault_on_out_of_service_item_only_schedules_a_task(client, login, users):
    item = make_equipment(status="out_of_service")
    login("staff@test.example")
    page = client.post("/faults/new", data={
        "equipment_id": item.id, "title": "Cracked housing", "severity": "high",
        "description": "Plastic housing cracked at the hinge.",
    }, follow_redirects=True).get_data(as_text=True)
    assert "A maintenance task has been scheduled." in page
    assert "Equipment is now" not in page
    assert item.status == "out_of_service"


def test_refused_task_status_change_shows_message(client, login, users):
    task = make_task(make_equipment(), status="completed")
    login("technician@test.example")
    page = client.post(f"/maintenance/{task.id}/status", data={"status": "scheduled"},
                       follow_redirects=True).get_data(as_text=True)
    assert "cannot change from completed to scheduled" in page


def test_database_error_shows_friendly_500_page(app, client, login, users):
    app.config["PROPAGATE_EXCEPTIONS"] = False     # behave like production
    login("staff@test.example")
    failure = OperationalError("SELECT", {}, Exception("database is locked"))
    with patch("app.equipment.search_equipment", side_effect=failure):
        response = client.get("/equipment/")
    page = response.get_data(as_text=True)
    assert response.status_code == 500
    assert "Something went wrong" in page
    assert "database is locked" not in page and "Traceback" not in page


def test_ready_check_reports_database_failure(app, client):
    assert client.get("/health/ready").get_json() == {"status": "ok", "database": "ok"}
    with patch("app.routes.db.session.execute", side_effect=OperationalError("x", {}, None)):
        response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.get_json()["database"] == "error"


def first_option(page, select_id):
    import re
    block = page.split(f'id="{select_id}"', 1)[1]
    return re.search(r'<option value="([a-z_]+)"', block).group(1)


def test_status_dropdowns_offer_the_next_workflow_step_first(client, login, users):
    """Defect DEF-B07: options were sorted alphabetically, so "Cancelled"
    was the default and one click on Update cancelled the task."""
    item = make_equipment()
    scheduled = make_task(item, status="scheduled")
    started = make_task(item, status="in_progress")
    fault = make_fault(item, users["staff"])
    login("technician@test.example")

    tasks_page = client.get("/maintenance/").get_data(as_text=True)
    faults_page = client.get("/faults/").get_data(as_text=True)

    assert first_option(tasks_page, f"task-select-{scheduled.id}") == "in_progress"
    assert first_option(tasks_page, f"task-select-{started.id}") == "completed"
    assert first_option(faults_page, f"fault-select-{fault.id}") == "in_progress"
