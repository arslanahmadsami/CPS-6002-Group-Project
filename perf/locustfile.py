"""Q4 performance: Locust load test for inventory, faults, maintenance and reports.

Two kinds of simulated user, in the ratio 3 staff : 1 technician:
- StaffUser browses and searches the inventory, opens items and reports
  low-severity faults (low, so the load test does not change equipment status).
- TechnicianUser checks maintenance and overdue tasks and views reports.

Start the app with seed data first (see docs/testing/member-b-performance.md),
then for example:

    locust -f perf/locustfile.py --host http://127.0.0.1:5000 --headless \
        -u 50 -r 10 -t 60s --csv reports/perf/u50

Users log in with the seed accounts and SEED_PASSWORD from the environment.
"""

import os
import random
import re
import uuid

from locust import HttpUser, between, task

PASSWORD = os.environ.get("SEED_PASSWORD", "")
STAFF = ["priya.shah@lab.example", "tom.fischer@lab.example"]
TECHNICIANS = ["sam.patel@lab.example", "jordan.lee@lab.example"]
SEARCHES = ["microscope", "osc", "Lab", "centrifuge", "MIC-001", "printer", "zzz", "%"]
STATUSES = ["", "available", "booked", "under_maintenance", "out_of_service"]
TOKEN = re.compile(r'name="csrf_token" value="([^"]+)"')


class LabUser(HttpUser):
    abstract = True
    wait_time = between(1, 3)
    accounts = []

    def on_start(self):
        page = self.client.get("/login", name="/login [GET]")
        token = TOKEN.search(page.text).group(1)
        with self.client.post("/login", name="/login [POST]", catch_response=True, data={
            "email": random.choice(self.accounts), "password": PASSWORD, "csrf_token": token,
        }) as response:
            if "Log out" not in response.text:
                response.failure("login failed")

    def check(self, url, name, expected_text):
        with self.client.get(url, name=name, catch_response=True) as response:
            if response.status_code != 200 or expected_text not in response.text:
                response.failure(f"unexpected page ({response.status_code})")


class StaffUser(LabUser):
    weight = 3
    accounts = STAFF

    @task(3)
    def list_equipment(self):
        self.check("/equipment/", "/equipment/", "Equipment inventory")

    @task(4)
    def search(self):
        query = random.choice(SEARCHES)
        status = random.choice(STATUSES)
        self.check(f"/equipment/?q={query}&status={status}", "/equipment/?q=[search]", "found.")

    @task(2)
    def view_item(self):
        self.check(f"/equipment/{random.randint(1, 10)}", "/equipment/[id]", "Fault reports")

    @task(1)
    def list_faults(self):
        self.check("/faults/", "/faults/", "Fault reports")

    @task(1)
    def report_fault(self):
        page = self.client.get("/faults/new", name="/faults/new [GET]")
        token = TOKEN.search(page.text).group(1)
        with self.client.post("/faults/new", name="/faults/new [POST]", catch_response=True,
                              data={
                                  "equipment_id": random.randint(1, 10),
                                  "title": f"Load test {uuid.uuid4().hex[:8]}",
                                  "description": "Created by the Locust load test.",
                                  "severity": "low", "csrf_token": token,
                              }) as response:
            if "reported for" not in response.text:
                response.failure("fault not saved")


class TechnicianUser(LabUser):
    weight = 1
    accounts = TECHNICIANS

    @task(3)
    def open_tasks(self):
        self.check("/maintenance/", "/maintenance/", "Maintenance tasks")

    @task(2)
    def overdue_tasks(self):
        self.check("/maintenance/?show=overdue", "/maintenance/?show=overdue", "Overdue")

    @task(2)
    def report(self):
        days = random.choice([1, 7, 30, 365])
        self.check(f"/reports/?days={days}", "/reports/?days=[n]", "Overdue tasks")

    @task(1)
    def report_csv(self):
        self.check("/reports/summary.csv", "/reports/summary.csv", "section,item,value")
