"""Q2 functional tests: inventory and search through the web pages (R1)."""

from app.models import Equipment, FaultReport, MaintenanceTask
from tests.factories import make_equipment, make_fault, make_task


def test_search_page_shows_matching_items_and_count(client, login, users):
    make_equipment("OSC-001", "Digital oscilloscope", "Physics Lab")
    make_equipment("MIC-001", "Compound microscope", "Biology Lab")
    login("staff@test.example")

    page = client.get("/equipment/?q=oscillo").get_data(as_text=True)

    assert 'data-testid="equipment-row-OSC-001"' in page
    assert 'data-testid="equipment-row-MIC-001"' not in page
    assert "1 item found." in page


def test_search_with_invalid_status_returns_400(client, login, users):
    login("staff@test.example")
    response = client.get("/equipment/?status=broken")
    assert response.status_code == 400
    assert "Choose a valid status." in response.get_data(as_text=True)


def test_search_text_is_escaped_in_the_page(client, login, users):
    login("staff@test.example")
    page = client.get("/equipment/?q=<script>alert(1)</script>").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page


def test_admin_adds_equipment(client, login, users):
    login("admin@test.example")
    response = client.post("/equipment/new", data={
        "asset_tag": "prn-002", "name": "3D printer", "location": "Workshop",
        "description": "Resin", "status": "available",
    }, follow_redirects=True)

    assert response.status_code == 200
    assert "PRN-002 added." in response.get_data(as_text=True)
    assert Equipment.query.filter_by(asset_tag="PRN-002").one().name == "3D printer"


def test_invalid_add_shows_errors_and_saves_nothing(client, login, users):
    login("admin@test.example")
    response = client.post("/equipment/new", data={
        "asset_tag": "P-1", "name": "", "location": "Workshop", "status": "available",
    })
    page = response.get_data(as_text=True)

    assert response.status_code == 400
    assert 'data-testid="error-asset_tag"' in page
    assert 'data-testid="error-name"' in page
    assert 'aria-invalid="true"' in page
    assert Equipment.query.count() == 0


def test_admin_edits_equipment_but_not_its_status(client, login, users):
    item = make_equipment("OSC-001", status="booked")
    login("admin@test.example")
    client.post(f"/equipment/{item.id}/edit", data={
        "asset_tag": "OSC-001", "name": "Renamed", "location": "Room 2",
        "description": "", "status": "available",
    })
    assert item.name == "Renamed"
    assert item.location == "Room 2"
    assert item.status == "booked"


def test_edit_to_duplicate_tag_is_refused(client, login, users):
    make_equipment("OSC-001")
    other = make_equipment("OSC-002")
    login("admin@test.example")
    response = client.post(f"/equipment/{other.id}/edit", data={
        "asset_tag": "OSC-001", "name": "x", "location": "y",
    })
    assert response.status_code == 400
    assert other.asset_tag == "OSC-002"


def test_delete_removes_item_and_its_history(client, login, users):
    item = make_equipment()
    make_fault(item, users["staff"])
    make_task(item)
    login("admin@test.example")

    client.post(f"/equipment/{item.id}/delete")

    assert Equipment.query.count() == 0
    assert FaultReport.query.count() == 0
    assert MaintenanceTask.query.count() == 0


def test_unknown_equipment_returns_404(client, login, users):
    login("staff@test.example")
    assert client.get("/equipment/999").status_code == 404


def test_details_page_lists_faults_and_tasks(client, login, users):
    item = make_equipment()
    make_fault(item, users["staff"], title="Blank display")
    make_task(item, description="Replace screen")
    login("staff@test.example")
    page = client.get(f"/equipment/{item.id}").get_data(as_text=True)
    assert "Blank display" in page
    assert "Replace screen" in page
