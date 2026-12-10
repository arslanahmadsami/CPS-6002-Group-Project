"""Equipment status rules and page (requirements R5.1 to R5.4).

The allowed status changes are kept in one table, ALLOWED_TRANSITIONS,
so the page and the tests use exactly the same rules.
"""

import logging

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.audit import record
from app.extensions import db
from app.models import EQUIPMENT_STATUSES, Equipment
from app.permissions import can, permission_required

bp = Blueprint("status", __name__, url_prefix="/status")

STATUS_LABELS = {
    "available": "Available",
    "booked": "Booked",
    "under_maintenance": "Under maintenance",
    "out_of_service": "Out of service",
}

# Which status each status may change to (R5.2). Anything not listed is refused.
ALLOWED_TRANSITIONS = {
    "available": {"booked", "under_maintenance", "out_of_service"},
    "booked": {"available", "under_maintenance"},
    "under_maintenance": {"available", "out_of_service"},
    "out_of_service": {"under_maintenance"},
}


def is_allowed_transition(current, new):
    """Return True if equipment may move from `current` status to `new` status."""
    return new in ALLOWED_TRANSITIONS.get(current, set())


def next_statuses(current):
    """The statuses equipment can move to next, in a fixed order for the page."""
    return [s for s in EQUIPMENT_STATUSES if is_allowed_transition(current, s)]


def change_status(equipment, new_status):
    """Apply a status change if the rules allow it.

    Returns None on success, or an error message if the change is refused.
    The caller is responsible for committing the database session.
    """
    if new_status not in EQUIPMENT_STATUSES:
        return f"'{new_status}' is not a valid status."
    if new_status == equipment.status:
        return f"{equipment.asset_tag} is already {STATUS_LABELS[new_status].lower()}."
    if not is_allowed_transition(equipment.status, new_status):
        return (
            f"{equipment.asset_tag} cannot change from "
            f"{STATUS_LABELS[equipment.status].lower()} to "
            f"{STATUS_LABELS[new_status].lower()}."
        )
    equipment.status = new_status
    return None


@bp.route("/")
@permission_required("view_equipment")
def list_status():
    equipment = Equipment.query.order_by(Equipment.asset_tag).all()
    return render_template(
        "status/list.html",
        equipment=equipment,
        labels=STATUS_LABELS,
        next_statuses=next_statuses,
        can_change=can(current_user, "change_status"),
    )


@bp.route("/<int:equipment_id>", methods=["POST"])
@permission_required("change_status")
def update_status(equipment_id):
    equipment = db.get_or_404(Equipment, equipment_id)
    old_status = equipment.status
    new_status = request.form.get("status", "")

    error = change_status(equipment, new_status)
    if error:
        record(
            "status_change_refused",
            f"{equipment.asset_tag}: {old_status} -> {new_status[:30]!r}",
            user=current_user,
            level=logging.WARNING,
        )
        flash(error, "error")
    else:
        db.session.commit()
        record(
            "status_change",
            f"{equipment.asset_tag}: {old_status} -> {new_status}",
            user=current_user,
        )
        flash(
            f"{equipment.asset_tag} is now {STATUS_LABELS[new_status].lower()}.", "success"
        )

    return redirect(url_for("status.list_status"))
