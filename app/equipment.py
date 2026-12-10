"""Equipment inventory and search (requirements R1.1 to R1.7).

Everyone who is logged in can list, search and view equipment.
Only admins can add, edit or delete it (R6.2).
"""

import re

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import or_

from app.extensions import db
from app.models import EQUIPMENT_STATUSES, Equipment
from app.permissions import can, permission_required
from app.status import STATUS_LABELS
from app.validation import check_length, clean_text

bp = Blueprint("equipment", __name__, url_prefix="/equipment")

ASSET_TAG_PATTERN = re.compile(r"^[A-Z]{2,5}-[0-9]{3}$")  # e.g. MIC-001, SPEC-001
NAME_MAX_LENGTH = 100
LOCATION_MAX_LENGTH = 100
DESCRIPTION_MAX_LENGTH = 500
SEARCH_MAX_LENGTH = 100


def validate_equipment(data, existing_id=None):
    """Check the values from the add or edit equipment form (R1.2, R1.3).

    `existing_id` is the id of the equipment being edited, so that keeping its
    own asset tag is not reported as a duplicate. Returns (cleaned, errors).
    """
    cleaned = {
        "asset_tag": clean_text(data, "asset_tag").upper(),
        "name": clean_text(data, "name"),
        "location": clean_text(data, "location"),
        "description": clean_text(data, "description"),
        "status": clean_text(data, "status") or "available",
    }
    errors = {}

    if not cleaned["asset_tag"]:
        errors["asset_tag"] = "Asset tag is required."
    elif not ASSET_TAG_PATTERN.match(cleaned["asset_tag"]):
        errors["asset_tag"] = (
            "Asset tag must be 2 to 5 letters, a dash and 3 digits, for example MIC-001."
        )
    else:
        duplicate = Equipment.query.filter_by(asset_tag=cleaned["asset_tag"]).first()
        if duplicate is not None and duplicate.id != existing_id:
            errors["asset_tag"] = "Another item already uses this asset tag."

    check_length(errors, "name", cleaned["name"], "Name", 1, NAME_MAX_LENGTH)
    check_length(errors, "location", cleaned["location"], "Location", 1, LOCATION_MAX_LENGTH)
    check_length(
        errors, "description", cleaned["description"], "Description", 0, DESCRIPTION_MAX_LENGTH
    )

    if cleaned["status"] not in EQUIPMENT_STATUSES:
        errors["status"] = "Choose a valid status."

    return cleaned, errors


def _escape_like(text):
    """Escape the LIKE wildcards % and _ so they are searched for literally."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_equipment(query="", status="", location=""):
    """Search the inventory (R1.5, R1.6).

    `query` matches part of the asset tag, name, location or description,
    ignoring upper/lower case. `status` and `location` are exact filters;
    an empty value means "any". Returns (results, error_message_or_None).
    """
    query = (query or "").strip()
    status = (status or "").strip()
    location = (location or "").strip()

    if len(query) > SEARCH_MAX_LENGTH:
        return [], f"Search text must be at most {SEARCH_MAX_LENGTH} characters."
    if status and status not in EQUIPMENT_STATUSES:
        return [], "Choose a valid status."

    results = Equipment.query
    if query:
        pattern = f"%{_escape_like(query)}%"
        results = results.filter(
            or_(
                Equipment.asset_tag.ilike(pattern, escape="\\"),
                Equipment.name.ilike(pattern, escape="\\"),
                Equipment.location.ilike(pattern, escape="\\"),
                Equipment.description.ilike(pattern, escape="\\"),
            )
        )
    if status:
        results = results.filter(Equipment.status == status)
    if location:
        results = results.filter(Equipment.location == location)

    return results.order_by(Equipment.asset_tag).all(), None


def all_locations():
    rows = db.session.query(Equipment.location).distinct().order_by(Equipment.location)
    return [row[0] for row in rows]


@bp.route("/")
@permission_required("view_equipment")
def list_equipment():
    query = request.args.get("q", "")
    status = request.args.get("status", "")
    location = request.args.get("location", "")
    results, error = search_equipment(query, status, location)
    return render_template(
        "equipment/list.html",
        equipment=results,
        error=error,
        query=query,
        status=status,
        location=location,
        statuses=EQUIPMENT_STATUSES,
        locations=all_locations(),
        labels=STATUS_LABELS,
        can_manage=can(current_user, "manage_equipment"),
    ), (400 if error else 200)


@bp.route("/<int:equipment_id>")
@permission_required("view_equipment")
def view_equipment(equipment_id):
    item = db.get_or_404(Equipment, equipment_id)
    return render_template(
        "equipment/detail.html",
        item=item,
        labels=STATUS_LABELS,
        can_manage=can(current_user, "manage_equipment"),
    )


@bp.route("/new", methods=["GET", "POST"])
@permission_required("manage_equipment")
def new_equipment():
    form = {"asset_tag": "", "name": "", "location": "", "description": "", "status": "available"}
    errors = {}
    if request.method == "POST":
        form, errors = validate_equipment(request.form)
        if not errors:
            item = Equipment(**form)
            db.session.add(item)
            db.session.commit()
            current_app.logger.info("Equipment %s added by %s", item.asset_tag, current_user.email)
            flash(f"{item.asset_tag} added.", "success")
            return redirect(url_for("equipment.view_equipment", equipment_id=item.id))
    return render_template(
        "equipment/form.html", form=form, errors=errors, statuses=EQUIPMENT_STATUSES,
        labels=STATUS_LABELS, item=None,
    ), (400 if errors else 200)


@bp.route("/<int:equipment_id>/edit", methods=["GET", "POST"])
@permission_required("manage_equipment")
def edit_equipment(equipment_id):
    item = db.get_or_404(Equipment, equipment_id)
    form = {
        "asset_tag": item.asset_tag, "name": item.name, "location": item.location,
        "description": item.description, "status": item.status,
    }
    errors = {}
    if request.method == "POST":
        # Status is changed on the status page (R5), so it is not edited here.
        data = request.form.to_dict()
        data["status"] = item.status
        form, errors = validate_equipment(data, existing_id=item.id)
        if not errors:
            item.asset_tag = form["asset_tag"]
            item.name = form["name"]
            item.location = form["location"]
            item.description = form["description"]
            db.session.commit()
            flash(f"{item.asset_tag} updated.", "success")
            return redirect(url_for("equipment.view_equipment", equipment_id=item.id))
    return render_template(
        "equipment/form.html", form=form, errors=errors, statuses=EQUIPMENT_STATUSES,
        labels=STATUS_LABELS, item=item,
    ), (400 if errors else 200)


@bp.route("/<int:equipment_id>/delete", methods=["POST"])
@permission_required("manage_equipment")
def delete_equipment(equipment_id):
    item = db.get_or_404(Equipment, equipment_id)
    tag = item.asset_tag
    db.session.delete(item)
    db.session.commit()
    current_app.logger.info("Equipment %s deleted by %s", tag, current_user.email)
    flash(f"{tag} deleted.", "success")
    return redirect(url_for("equipment.list_equipment"))
