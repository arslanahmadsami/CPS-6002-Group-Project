"""Small helpers that create rows for Member B's tests (inventory, faults,
maintenance and reports). They add to the session and commit, and return
the new object.
"""

from datetime import date, datetime

from app.extensions import db
from app.models import Equipment, FaultReport, MaintenanceTask

# A fixed "today" so date tests give the same answer on any day they run.
TODAY = date(2026, 12, 8)


def make_equipment(asset_tag="FAC-001", name="Test item", location="Test Lab",
                   status="available", description=""):
    item = Equipment(asset_tag=asset_tag, name=name, location=location,
                     status=status, description=description)
    db.session.add(item)
    db.session.commit()
    return item


def make_fault(equipment, reporter, title="Display is blank", severity="medium",
               status="open", created_at=None, description="It does not turn on at all."):
    fault = FaultReport(equipment=equipment, reported_by=reporter, title=title,
                        description=description, severity=severity, status=status,
                        created_at=created_at or datetime.now())
    db.session.add(fault)
    db.session.commit()
    return fault


def make_task(equipment, due_date=TODAY, status="scheduled", technician=None,
              description="Routine service", completed_at=None):
    task = MaintenanceTask(equipment=equipment, due_date=due_date, status=status,
                           technician=technician, description=description,
                           completed_at=completed_at)
    db.session.add(task)
    db.session.commit()
    return task
