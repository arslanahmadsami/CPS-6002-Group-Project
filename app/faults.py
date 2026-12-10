"""Fault reporting (requirements R3.1 to R3.7).

What happens when a fault is reported depends on its severity, the current
status of the equipment and whether the same fault is already open. These
rules are a decision table (R3.4), coded once in `decide_fault_outcome`
so that the page and the tests use exactly the same rules.
"""

from datetime import datetime, timedelta

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.extensions import db
from app.models import FAULT_SEVERITIES, FAULT_STATUSES, Equipment, FaultReport, MaintenanceTask
from app.permissions import can, permission_required
from app.status import STATUS_LABELS, change_status
from app.validation import check_length, clean_text, parse_int, today

bp = Blueprint("faults", __name__, url_prefix="/faults")

TITLE_MIN_LENGTH = 5
TITLE_MAX_LENGTH = 120
DESCRIPTION_MIN_LENGTH = 10
DESCRIPTION_MAX_LENGTH = 1000

SEVERITY_LABELS = {"low": "Low", "medium": "Medium", "high": "High", "critical": "Critical"}
FAULT_STATUS_LABELS = {"open": "Open", "in_progress": "In progress", "resolved": "Resolved"}

# How many days after the report an automatic maintenance task is due (R3.4).
TASK_DUE_DAYS = {"high": 2, "critical": 0}

# Equipment status change for a new high or critical fault (R3.4).
# A status that is not listed is left unchanged. Booked equipment cannot go
# straight to out_of_service (R5.2), so a critical fault on booked equipment
# puts it under maintenance instead.
STATUS_CHANGE_ON_FAULT = {
    "high": {"available": "under_maintenance", "booked": "under_maintenance"},
    "critical": {
        "available": "out_of_service",
        "booked": "under_maintenance",
        "under_maintenance": "out_of_service",
    },
}

# Allowed fault status changes (R3.6). "resolved" is final.
FAULT_TRANSITIONS = {
    "open": {"in_progress", "resolved"},
    "in_progress": {"resolved"},
    "resolved": set(),
}


def decide_fault_outcome(severity, equipment_status, duplicate_open):
    """The decision table for a new fault report (R3.4).

    Returns a dict:
      accepted     False if the report is refused as a duplicate
      new_status   the equipment status to change to, or None for no change
      task_due_in  days until an automatic maintenance task is due, or None
    """
    if duplicate_open:
        return {"accepted": False, "new_status": None, "task_due_in": None}

    if severity in ("low", "medium"):
        return {"accepted": True, "new_status": None, "task_due_in": None}

    new_status = STATUS_CHANGE_ON_FAULT[severity].get(equipment_status)
    return {"accepted": True, "new_status": new_status, "task_due_in": TASK_DUE_DAYS[severity]}


def validate_fault(data):
    """Check the values from the report fault form (R3.2). Returns (cleaned, errors)."""
    cleaned = {
        "equipment_id": parse_int(data.get("equipment_id")),
        "title": clean_text(data, "title"),
        "description": clean_text(data, "description"),
        "severity": clean_text(data, "severity"),
    }
    errors = {}

    equipment_id = cleaned["equipment_id"]
    if equipment_id is None or db.session.get(Equipment, equipment_id) is None:
        errors["equipment_id"] = "Choose the equipment that has the fault."

    check_length(errors, "title", cleaned["title"], "Title", TITLE_MIN_LENGTH, TITLE_MAX_LENGTH)
    check_length(
        errors, "description", cleaned["description"], "Description",
        DESCRIPTION_MIN_LENGTH, DESCRIPTION_MAX_LENGTH,
    )
    if cleaned["severity"] not in FAULT_SEVERITIES:
        errors["severity"] = "Choose a severity."

    return cleaned, errors


def has_duplicate_open_fault(equipment_id, title):
    """True if the equipment already has an unresolved fault with the same title (R3.3)."""
    existing = FaultReport.query.filter(
        FaultReport.equipment_id == equipment_id,
        FaultReport.status != "resolved",
        db.func.lower(FaultReport.title) == title.lower(),
    ).first()
    return existing is not None


def report_fault(cleaned, reporter, on_date=None):
    """Save a validated fault report and apply the decision table.

    Returns (fault_or_None, outcome). The caller commits the session.
    """
    on_date = on_date or today()
    equipment = db.session.get(Equipment, cleaned["equipment_id"])
    outcome = decide_fault_outcome(
        cleaned["severity"], equipment.status,
        has_duplicate_open_fault(equipment.id, cleaned["title"]),
    )
    if not outcome["accepted"]:
        return None, outcome

    fault = FaultReport(
        equipment=equipment, reported_by=reporter, title=cleaned["title"],
        description=cleaned["description"], severity=cleaned["severity"], status="open",
    )
    db.session.add(fault)

    if outcome["new_status"] is not None:
        change_status(equipment, outcome["new_status"])
    if outcome["task_due_in"] is not None:
        db.session.add(MaintenanceTask(
            equipment=equipment,
            description=f"Investigate fault: {cleaned['title']}"[:200],
            due_date=on_date + timedelta(days=outcome["task_due_in"]),
            status="scheduled",
        ))
    return fault, outcome


def change_fault_status(fault, new_status, now=None):
    """Move a fault to a new status if allowed (R3.6). Returns None or an error message."""
    if new_status not in FAULT_STATUSES:
        return f"'{new_status}' is not a valid fault status."
    if new_status not in FAULT_TRANSITIONS[fault.status]:
        return (
            f"Fault #{fault.id} cannot change from {FAULT_STATUS_LABELS[fault.status].lower()} "
            f"to {FAULT_STATUS_LABELS[new_status].lower()}."
        )
    fault.status = new_status
    if new_status == "resolved":
        fault.resolved_at = now or datetime.now()
    return None


@bp.route("/")
@permission_required("report_fault")
def list_faults():
    show = request.args.get("show", "unresolved")
    faults = FaultReport.query
    if show != "all":
        faults = faults.filter(FaultReport.status != "resolved")
    faults = faults.order_by(FaultReport.created_at.desc(), FaultReport.id.desc()).all()
    return render_template(
        "faults/list.html", faults=faults, show=show,
        severity_labels=SEVERITY_LABELS, status_labels=FAULT_STATUS_LABELS,
        transitions=FAULT_TRANSITIONS, can_manage=can(current_user, "manage_maintenance"),
    )


@bp.route("/new", methods=["GET", "POST"])
@permission_required("report_fault")
def new_fault():
    form = {
        "equipment_id": parse_int(request.args.get("equipment_id")),
        "title": "", "description": "", "severity": "medium",
    }
    errors = {}
    if request.method == "POST":
        form, errors = validate_fault(request.form)
        if not errors:
            fault, outcome = report_fault(form, current_user)
            if fault is None:
                errors["title"] = "This fault has already been reported and is still open."
            else:
                db.session.commit()
                current_app.logger.info(
                    "Fault #%s (%s) reported on %s by %s", fault.id, fault.severity,
                    fault.equipment.asset_tag, current_user.email,
                )
                message = f"Fault #{fault.id} reported for {fault.equipment.asset_tag}."
                if outcome["new_status"]:
                    message += f" Equipment is now {STATUS_LABELS[outcome['new_status']].lower()}."
                if outcome["task_due_in"] is not None:
                    message += " A maintenance task has been scheduled."
                flash(message, "success")
                return redirect(url_for("faults.list_faults"))
    equipment = Equipment.query.order_by(Equipment.asset_tag).all()
    return render_template(
        "faults/new.html", form=form, errors=errors, equipment=equipment,
        severities=FAULT_SEVERITIES, severity_labels=SEVERITY_LABELS,
    ), (400 if errors else 200)


@bp.route("/<int:fault_id>/status", methods=["POST"])
@permission_required("manage_maintenance")
def update_fault_status(fault_id):
    fault = db.get_or_404(FaultReport, fault_id)
    error = change_fault_status(fault, request.form.get("status", ""))
    if error:
        flash(error, "error")
    else:
        db.session.commit()
        flash(f"Fault #{fault.id} is now {FAULT_STATUS_LABELS[fault.status].lower()}.", "success")
    return redirect(url_for("faults.list_faults"))
