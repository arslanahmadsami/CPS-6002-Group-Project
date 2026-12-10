"""Q4 performance: how response time grows with the amount of data.

Adds N extra fault reports and maintenance tasks to a seeded in-memory
database and times the pages that list or count them (no network, so this
measures the app and database only). Usage: python perf/data_volume.py
"""

import statistics
import sys
import time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Equipment, FaultReport, MaintenanceTask, User  # noqa: E402
from app.seed import seed_sample_data  # noqa: E402
from config import TestConfig  # noqa: E402

PAGES = ["/equipment/?q=lab", "/faults/", "/maintenance/?show=all", "/reports/"]


def timed(client, url, repeats=5):
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        response = client.get(url)
        times.append((time.perf_counter() - start) * 1000)
        assert response.status_code == 200, url
    return statistics.median(times)


print("| Extra faults and tasks | " + " | ".join(PAGES) + " |")
print("|---|" + "---|" * len(PAGES))
for extra in (0, 500, 2000, 5000):
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        seed_sample_data("volume-pass-1")
        user = User.query.filter_by(role="staff").first()
        items = Equipment.query.all()
        for n in range(extra):
            item = items[n % len(items)]
            db.session.add(FaultReport(equipment=item, reported_by=user, title=f"Fault {n}",
                                       description="Volume test fault.", severity="low"))
            db.session.add(MaintenanceTask(equipment=item, description=f"Task {n}",
                                           due_date=date.today() + timedelta(days=n % 30)))
        db.session.commit()
        client = app.test_client()
        client.post("/login", data={"email": "sam.patel@lab.example",
                                    "password": "volume-pass-1"})
        row = [f"{timed(client, url):.0f} ms" for url in PAGES]
        print(f"| {extra} | " + " | ".join(row) + " |")
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
