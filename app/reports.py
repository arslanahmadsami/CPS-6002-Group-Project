"""Reports (requirements R7.1 to R7.5).

Admins and technicians can view a summary of equipment, faults and
maintenance (R6.2). All totals are worked out in `build_report`, so the
page, the CSV download and the tests use the same numbers.
"""

import csv
import io
from datetime import datetime, time, timedelta

from flask import Blueprint, Response, render_template, request

from app.extensions import db
from app.maintenance import OPEN_STATUSES, TASK_STATUS_LABELS, days_overdue, overdue_tasks
from app.models import (
    EQUIPMENT_STATUSES,
    FAULT_SEVERITIES,
    FAULT_STATUSES,
    Equipment,
    FaultReport,
    MaintenanceTask,
)
from app.permissions import permission_required
from app.status import STATUS_LABELS
from app.validation import parse_int, today

bp = Blueprint("reports", __name__, url_prefix="/reports")

DEFAULT_PERIOD_DAYS = 30
MIN_PERIOD_DAYS = 1
MAX_PERIOD_DAYS = 365


def validate_period(value):
    """The reporting period in days (R7.3): a whole number from 1 to 365.

    Returns (days, error). An empty value means the default of 30 days.
    """
    if value is None or str(value).strip() == "":
        return DEFAULT_PERIOD_DAYS, None
    days = parse_int(value)
    if days is None or not MIN_PERIOD_DAYS <= days <= MAX_PERIOD_DAYS:
        return DEFAULT_PERIOD_DAYS, (
            f"The period must be a whole number of days from {MIN_PERIOD_DAYS} "
            f"to {MAX_PERIOD_DAYS}."
        )
    return days, None


def _count_by(model, column, values):
    """{value: count} for every allowed value, including values with 0 rows."""
    counts = dict(db.session.query(column, db.func.count(model.id)).group_by(column).all())
    return {value: counts.get(value, 0) for value in values}


def build_report(on_date, period_days=DEFAULT_PERIOD_DAYS):
    """Work out all report figures for `on_date` (R7.1 to R7.4).

    The period covers the last `period_days` days including `on_date`, so a
    1-day period is just `on_date` itself.
    """
    period_start = datetime.combine(on_date - timedelta(days=period_days - 1), time.min)
    period_end = datetime.combine(on_date + timedelta(days=1), time.min)

    equipment_by_status = _count_by(Equipment, Equipment.status, EQUIPMENT_STATUSES)
    faults_by_status = _count_by(FaultReport, FaultReport.status, FAULT_STATUSES)
    tasks_by_status = _count_by(MaintenanceTask, MaintenanceTask.status, TASK_STATUS_LABELS)

    unresolved = FaultReport.query.filter(FaultReport.status != "resolved")
    unresolved_by_severity = {s: 0 for s in FAULT_SEVERITIES}
    for fault in unresolved:
        unresolved_by_severity[fault.severity] = unresolved_by_severity.get(fault.severity, 0) + 1

    faults_in_period = FaultReport.query.filter(
        FaultReport.created_at >= period_start, FaultReport.created_at < period_end
    ).count()

    completed_in_period = MaintenanceTask.query.filter(
        MaintenanceTask.status == "completed",
        MaintenanceTask.completed_at >= period_start,
        MaintenanceTask.completed_at < period_end,
    ).all()
    on_time = sum(1 for t in completed_in_period if t.completed_at.date() <= t.due_date)

    overdue = overdue_tasks(on_date)
    in_service = equipment_by_status["available"] + equipment_by_status["booked"]
    total_equipment = sum(equipment_by_status.values())

    return {
        "on_date": on_date,
        "period_days": period_days,
        "equipment_by_status": equipment_by_status,
        "equipment_total": total_equipment,
        "availability_percent": (
            round(100 * in_service / total_equipment, 1) if total_equipment else 0.0
        ),
        "faults_by_status": faults_by_status,
        "faults_total": sum(faults_by_status.values()),
        "unresolved_by_severity": unresolved_by_severity,
        "unresolved_total": sum(unresolved_by_severity.values()),
        "faults_in_period": faults_in_period,
        "tasks_by_status": tasks_by_status,
        "tasks_total": sum(tasks_by_status.values()),
        "open_tasks": sum(tasks_by_status[s] for s in OPEN_STATUSES),
        "overdue_tasks": [(t, days_overdue(t, on_date)) for t in overdue],
        "overdue_total": len(overdue),
        "completed_in_period": len(completed_in_period),
        "completed_on_time": on_time,
        "completed_late": len(completed_in_period) - on_time,
    }


def report_rows(report):
    """The report as (section, item, value) rows for the CSV download (R7.5)."""
    rows = [("equipment", STATUS_LABELS[s], n) for s, n in report["equipment_by_status"].items()]
    rows.append(("equipment", "Total", report["equipment_total"]))
    rows.append(("equipment", "Availability %", report["availability_percent"]))
    rows += [("unresolved faults", s, n) for s, n in report["unresolved_by_severity"].items()]
    rows.append(("unresolved faults", "Total", report["unresolved_total"]))
    rows.append(("faults", f"Reported in last {report['period_days']} days",
                 report["faults_in_period"]))
    rows += [
        ("maintenance", TASK_STATUS_LABELS[s], n) for s, n in report["tasks_by_status"].items()
    ]
    rows.append(("maintenance", "Total", report["tasks_total"]))
    rows.append(("maintenance", "Overdue", report["overdue_total"]))
    rows.append(("maintenance", "Completed on time in period", report["completed_on_time"]))
    rows.append(("maintenance", "Completed late in period", report["completed_late"]))
    return rows


@bp.route("/")
@permission_required("view_reports")
def summary():
    period_days, error = validate_period(request.args.get("days"))
    report = build_report(today(), period_days)
    return render_template(
        "reports/summary.html", report=report, error=error,
        status_labels=STATUS_LABELS, task_labels=TASK_STATUS_LABELS,
    ), (400 if error else 200)


@bp.route("/summary.csv")
@permission_required("view_reports")
def summary_csv():
    period_days, error = validate_period(request.args.get("days"))
    if error:
        return Response(error, status=400, mimetype="text/plain")
    report = build_report(today(), period_days)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(("section", "item", "value"))
    writer.writerows(report_rows(report))
    return Response(
        buffer.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=lab-report.csv"},
    )
