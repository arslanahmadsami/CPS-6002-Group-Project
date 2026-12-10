"""Q2 integration: who can open Member B's pages (R6.2, R6.3).

Every page is requested as each role and as a visitor who is not logged in.
"""

import pytest

from tests.factories import make_equipment

OK, FORBIDDEN, LOGIN = 200, 403, 302

# (method, url, admin, technician, staff)
PAGES = [
    ("GET", "/equipment/", OK, OK, OK),
    ("GET", "/equipment/{id}", OK, OK, OK),
    ("GET", "/equipment/new", OK, FORBIDDEN, FORBIDDEN),
    ("GET", "/equipment/{id}/edit", OK, FORBIDDEN, FORBIDDEN),
    ("POST", "/equipment/{id}/delete", 302, FORBIDDEN, FORBIDDEN),
    ("GET", "/faults/", OK, OK, OK),
    ("GET", "/faults/new", OK, OK, OK),
    ("POST", "/faults/{fault}/status", 302, 302, FORBIDDEN),
    ("GET", "/maintenance/", OK, OK, FORBIDDEN),
    ("GET", "/maintenance/new", OK, OK, FORBIDDEN),
    ("POST", "/maintenance/{task}/status", 302, 302, FORBIDDEN),
    ("GET", "/reports/", OK, OK, FORBIDDEN),
    ("GET", "/reports/summary.csv", OK, OK, FORBIDDEN),
]


@pytest.fixture
def ids(app, users):
    from tests.factories import make_fault, make_task
    item = make_equipment()
    fault = make_fault(item, users["staff"])
    task = make_task(item)
    return {"id": item.id, "fault": fault.id, "task": task.id}


def request(client, method, url):
    return client.get(url) if method == "GET" else client.post(url, data={"status": "x"})


@pytest.mark.parametrize("method, url, admin, technician, staff", PAGES)
@pytest.mark.parametrize("role", ["admin", "technician", "staff"])
def test_role_access(client, login, ids, method, url, admin, technician, staff, role):
    login(f"{role}@test.example")
    expected = {"admin": admin, "technician": technician, "staff": staff}[role]
    assert request(client, method, url.format(**ids)).status_code == expected


@pytest.mark.parametrize("method, url", [(m, u) for m, u, *_ in PAGES])
def test_visitor_is_sent_to_login(client, ids, method, url):
    response = request(client, method, url.format(**ids))
    assert response.status_code == LOGIN
    assert "/login" in response.headers["Location"]


@pytest.mark.parametrize("role, visible", [
    ("admin", {"equipment", "faults", "maintenance", "reports"}),
    ("technician", {"equipment", "faults", "maintenance", "reports"}),
    ("staff", {"equipment", "faults"}),
])
def test_menu_shows_only_permitted_pages(client, login, users, role, visible):
    page = login(f"{role}@test.example").get_data(as_text=True)
    for name in ("equipment", "faults", "maintenance", "reports"):
        assert (f'data-testid="nav-{name}"' in page) is (name in visible)
