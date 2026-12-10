"""Equipment booking (requirements R2.1 to R2.8).

The booking rules are plain functions (overlaps, find_clash, booking_errors)
so they can be tested on their own, without going through the web pages.
"""

import logging
import threading
from datetime import datetime, timedelta

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user

from app.audit import record
from app.extensions import db
from app.models import Booking, Equipment
from app.permissions import can, permission_required

bp = Blueprint("bookings", __name__, url_prefix="/bookings")

MAX_BOOKING_HOURS = 8
PURPOSE_MAX_LENGTH = 200
# One booking check-and-save at a time. This works for one server process
# (waitress with several threads); several processes would need a database lock.
BOOKING_LOCK = threading.Lock()

BOOKABLE_STATUSES = ("available", "booked")


def overlaps(start_a, end_a, start_b, end_b):
    """True if two time ranges overlap.

    Ranges that only touch (one ends exactly when the other starts) do not
    overlap, so back-to-back bookings are allowed (R2.4).
    """
    return start_a < end_b and start_b < end_a


def find_clash(equipment, start, end, ignore_booking_id=None):
    """Return an active booking for this equipment that overlaps start to end, or None.

    Cancelled bookings are ignored (R2.6).
    """
    bookings = Booking.query.filter_by(equipment_id=equipment.id, status="active")
    for booking in bookings:
        if booking.id == ignore_booking_id:
            continue
        if overlaps(start, end, booking.start_time, booking.end_time):
            return booking
    return None


def booking_errors(equipment, start, end, now):
    """Check a new booking against requirements R2.2 to R2.5.

    Returns a list of error messages. An empty list means the booking is valid.
    `now` is passed in so tests can control the current time.
    """
    if equipment is None:
        return ["Choose a piece of equipment."]
    if start is None or end is None:
        return ["Enter a valid date, start time and end time."]

    errors = []
    if start <= now:
        errors.append("The start time must be in the future.")
    if end <= start:
        errors.append("The end time must be after the start time.")
    elif end - start > timedelta(hours=MAX_BOOKING_HOURS):
        errors.append(f"A booking can be at most {MAX_BOOKING_HOURS} hours long.")
    if equipment.status not in BOOKABLE_STATUSES:
        status_text = equipment.status.replace("_", " ")
        errors.append(f"{equipment.asset_tag} cannot be booked while it is {status_text}.")

    if not errors:
        clash = find_clash(equipment, start, end)
        if clash is not None:
            errors.append(
                f"{equipment.asset_tag} is already booked from "
                f"{clash.start_time:%H:%M} to {clash.end_time:%H:%M} "
                f"on {clash.start_time:%d %b %Y}."
            )
    return errors


def parse_date_time(date_text, time_text):
    """Turn form values like '2026-12-08' and '10:30' into a datetime, or None if invalid."""
    try:
        return datetime.strptime(f"{date_text} {time_text}", "%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        return None


@bp.route("/")
@permission_required("book_equipment")
def list_bookings():
    """Admins see all bookings; everyone else sees only their own (R2.8)."""
    query = Booking.query.order_by(Booking.start_time.desc())
    if not can(current_user, "cancel_any_booking"):
        query = query.filter_by(user_id=current_user.id)
    return render_template("bookings/list.html", bookings=query.all(), now=datetime.now())


@bp.route("/new", methods=["GET", "POST"])
@permission_required("book_equipment")
def new_booking():
    bookable = (
        Equipment.query.filter(Equipment.status.in_(BOOKABLE_STATUSES))
        .order_by(Equipment.asset_tag)
        .all()
    )
    form = {"equipment_id": "", "date": "", "start_time": "", "end_time": "", "purpose": ""}
    errors = []

    if request.method == "POST":
        form = {key: request.form.get(key, "").strip() for key in form}
        equipment = None
        if form["equipment_id"].isdigit():
            equipment = db.session.get(Equipment, int(form["equipment_id"]))
        start = parse_date_time(form["date"], form["start_time"])
        end = parse_date_time(form["date"], form["end_time"])

        # Check and save under one lock, so two requests cannot both pass the
        # clash check before either booking is saved (R2.4)
        with BOOKING_LOCK:
            errors = booking_errors(equipment, start, end, now=datetime.now())
            if len(form["purpose"]) > PURPOSE_MAX_LENGTH:
                errors.append(f"The purpose must be at most {PURPOSE_MAX_LENGTH} characters.")
            if not errors:
                booking = Booking(
                    equipment=equipment,
                    user=current_user,
                    start_time=start,
                    end_time=end,
                    purpose=form["purpose"],
                )
                db.session.add(booking)
                db.session.commit()

        if not errors:
            record(
                "booking_created",
                f"booking {booking.id}: {equipment.asset_tag} "
                f"{start:%Y-%m-%d %H:%M} to {end:%H:%M}",
                user=current_user,
            )
            flash(
                f"Booked {equipment.asset_tag} on {start:%d %b %Y} "
                f"from {start:%H:%M} to {end:%H:%M}.",
                "success",
            )
            return redirect(url_for("bookings.list_bookings"))

    status = 400 if errors else 200
    return (
        render_template("bookings/new.html", equipment=bookable, form=form, errors=errors),
        status,
    )


@bp.route("/<int:booking_id>/cancel", methods=["POST"])
@permission_required("book_equipment")
def cancel_booking(booking_id):
    """Users can cancel their own bookings; admins can cancel any booking (R2.6)."""
    booking = db.get_or_404(Booking, booking_id)

    is_own = booking.user_id == current_user.id
    allowed = can(current_user, "cancel_own_booking") if is_own else can(
        current_user, "cancel_any_booking"
    )
    if not allowed:
        record(
            "cancel_refused",
            f"booking {booking.id}: not the owner",
            user=current_user,
            level=logging.WARNING,
        )
        abort(403)

    if booking.status == "cancelled":
        flash("This booking is already cancelled.", "error")
    else:
        booking.status = "cancelled"
        db.session.commit()
        record(
            "booking_cancelled",
            f"booking {booking.id}: {booking.equipment.asset_tag}",
            user=current_user,
        )
        flash(f"Booking for {booking.equipment.asset_tag} cancelled.", "success")

    return redirect(url_for("bookings.list_bookings"))
