"""Maintenance scheduling and overdue detection (requirements R4.1 to R4.8).

Admins and technicians manage maintenance tasks (R6.2). A task is overdue
when it is still open (scheduled or in progress) and its due date is
before today; a task due today is not overdue yet (R4.5).
"""

from datetime import datetime, timedelta

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.extensions import db
from app.models import MAINTENANCE_STATUSES, Equipment, MaintenanceTask, User
from app.permissions import permission_required
from app.status import STATUS_LABELS, change_status
from app.validation import check_length, clean_text, parse_date, parse_int, today

bp = Blueprint("maintenance", __name__, url_prefix="/maintenance")

DESCRIPTION_MIN_LENGTH = 5
DESCRIPTION_MAX_LENGTH = 200
MAX_DAYS_AHEAD = 365
OPEN_STATUSES = ("scheduled", "in_progress")

TASK_STATUS_LABELS = {
    "scheduled": "Scheduled",
    "in_progress": "In progress",
    "completed": "Completed",
    "cancelled": "Cancelled",
}

# Allowed task status changes (R4.6). Completed and cancelled are final.
TASK_TRANSITIONS = {
    "scheduled": {"in_progress", "completed", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


def is_overdue(task, on_date):
    """True if the task is still open and was due before `on_date` (R4.5)."""
    return task.status in OPEN_STATUSES and task.due_date < on_date


def days_overdue(task, on_date):
    """Whole days the task is overdue on `on_date`; 0 if it is not overdue."""
    if not is_overdue(task, on_date):
        return 0
    return (on_date - task.due_date).days


def overdue_tasks(on_date):
    """All overdue tasks, the most overdue first."""
    return (
        MaintenanceTask.query
        .filter(MaintenanceTask.status.in_(OPEN_STATUSES), MaintenanceTask.due_date < on_date)
        .order_by(MaintenanceTask.due_date, MaintenanceTask.id)
        .all()
    )


def assignable_technicians():
    return User.query.filter(User.role.in_(("technician", "admin"))).order_by(User.name).all()


def validate_task(data, on_date):
    """Check the values from the schedule maintenance form (R4.2, R4.3).

    The due date must be from today up to MAX_DAYS_AHEAD days ahead.
    The technician is optional; if given it must be a technician or admin.
    Returns (cleaned, errors).
    """
    cleaned = {
        "equipment_id": parse_int(data.get("equipment_id")),
        "description": clean_text(data, "description"),
        "due_date": parse_date(clean_text(data, "due_date")),
        "technician_id": None,
    }
    errors = {}

    equipment_id = cleaned["equipment_id"]
    if equipment_id is None or db.session.get(Equipment, equipment_id) is None:
        errors["equipment_id"] = "Choose the equipment to maintain."

    check_length(
        errors, "description", cleaned["description"], "Description",
        DESCRIPTION_MIN_LENGTH, DESCRIPTION_MAX_LENGTH,
    )

    due = cleaned["due_date"]
    if due is None:
        errors["due_date"] = "Enter the due date as YYYY-MM-DD."
    elif due < on_date:
        errors["due_date"] = "The due date cannot be in the past."
    elif due > on_date + timedelta(days=MAX_DAYS_AHEAD):
        errors["due_date"] = f"The due date must be within {MAX_DAYS_AHEAD} days."

    technician_value = clean_text(data, "technician_id")
    if technician_value:
        technician_id = parse_int(technician_value)
        technician = db.session.get(User, technician_id) if technician_id is not None else None
        if technician is None or technician.role not in ("technician", "admin"):
            errors["technician_id"] = "Choose a technician or leave it unassigned."
        else:
            cleaned["technician_id"] = technician_id

    return cleaned, errors


def change_task_status(task, new_status, now=None):
    """Move a task to a new status and update the equipment (R4.6, R4.7).

    Starting work puts in-service equipment under maintenance. Completing
    the last open task on equipment that is under maintenance makes it
    available again. Returns None or an error message; caller commits.
    """
    if new_status not in MAINTENANCE_STATUSES:
        return f"'{new_status}' is not a valid task status."
    if new_status not in TASK_TRANSITIONS[task.status]:
        return (
            f"Task #{task.id} cannot change from {TASK_STATUS_LABELS[task.status].lower()} "
            f"to {TASK_STATUS_LABELS[new_status].lower()}."
        )

    task.status = new_status
    equipment = task.equipment

    if new_status == "in_progress" and equipment.status in ("available", "booked"):
        change_status(equipment, "under_maintenance")

    if new_status == "completed":
        task.completed_at = now or datetime.now()
        others_open = MaintenanceTask.query.filter(
            MaintenanceTask.equipment_id == equipment.id,
            MaintenanceTask.id != task.id,
            MaintenanceTask.status.in_(OPEN_STATUSES),
        ).count()
        if equipment.status == "under_maintenance" and others_open == 0:
            change_status(equipment, "available")
    return None


@bp.route("/")
@permission_required("manage_maintenance")
def list_tasks():
    show = request.args.get("show", "open")
    on_date = today()
    if show == "overdue":
        tasks = overdue_tasks(on_date)
    else:
        tasks = MaintenanceTask.query
        if show != "all":
            tasks = tasks.filter(MaintenanceTask.status.in_(OPEN_STATUSES))
        tasks = tasks.order_by(MaintenanceTask.due_date, MaintenanceTask.id).all()
    return render_template(
        "maintenance/list.html", tasks=tasks, show=show, today=on_date,
        is_overdue=is_overdue, days_overdue=days_overdue,
        status_labels=TASK_STATUS_LABELS, transitions=TASK_TRANSITIONS,
        overdue_count=len(overdue_tasks(on_date)),
    )


@bp.route("/new", methods=["GET", "POST"])
@permission_required("manage_maintenance")
def new_task():
    on_date = today()
    form = {
        "equipment_id": parse_int(request.args.get("equipment_id")),
        "description": "", "due_date": on_date, "technician_id": None,
    }
    errors = {}
    if request.method == "POST":
        form, errors = validate_task(request.form, on_date)
        if not errors:
            task = MaintenanceTask(
                equipment_id=form["equipment_id"], description=form["description"],
                due_date=form["due_date"], technician_id=form["technician_id"],
                status="scheduled",
            )
            db.session.add(task)
            db.session.commit()
            current_app.logger.info(
                "Maintenance task #%s scheduled by %s", task.id, current_user.email
            )
            flash(f"Task #{task.id} scheduled for {task.equipment.asset_tag}.", "success")
            return redirect(url_for("maintenance.list_tasks"))
    return render_template(
        "maintenance/new.html", form=form, errors=errors, today=on_date,
        max_date=on_date + timedelta(days=MAX_DAYS_AHEAD),
        equipment=Equipment.query.order_by(Equipment.asset_tag).all(),
        technicians=assignable_technicians(),
    ), (400 if errors else 200)


@bp.route("/<int:task_id>/status", methods=["POST"])
@permission_required("manage_maintenance")
def update_task_status(task_id):
    task = db.get_or_404(MaintenanceTask, task_id)
    error = change_task_status(task, request.form.get("status", ""))
    if error:
        flash(error, "error")
    else:
        db.session.commit()
        message = f"Task #{task.id} is now {TASK_STATUS_LABELS[task.status].lower()}."
        message += (
            f" {task.equipment.asset_tag} is "
            f"{STATUS_LABELS[task.equipment.status].lower()}."
        )
        flash(message, "success")
    return redirect(url_for("maintenance.list_tasks", show=request.args.get("show", "open")))
