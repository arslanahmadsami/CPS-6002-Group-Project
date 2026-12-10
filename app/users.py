"""User management pages, for admins only (requirements R6.2 and R6.5)."""

import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.audit import record
from app.extensions import db
from app.models import ROLES, User
from app.permissions import permission_required

bp = Blueprint("users", __name__, url_prefix="/users")

NAME_MAX_LENGTH = 100
EMAIL_MAX_LENGTH = 120
PASSWORD_MIN_LENGTH = 8
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_new_user(data):
    """Check the values from the 'add user' form.

    Returns (cleaned_values, errors). `errors` maps a field name to a message
    and is empty when everything is valid.
    """
    cleaned = {
        "name": data.get("name", "").strip(),
        "email": data.get("email", "").strip().lower(),
        "role": data.get("role", ""),
        "password": data.get("password", ""),
    }
    errors = {}

    if not cleaned["name"]:
        errors["name"] = "Name is required."
    elif len(cleaned["name"]) > NAME_MAX_LENGTH:
        errors["name"] = f"Name must be at most {NAME_MAX_LENGTH} characters."

    if len(cleaned["email"]) > EMAIL_MAX_LENGTH or not EMAIL_PATTERN.match(cleaned["email"]):
        errors["email"] = "Enter a valid email address."
    elif User.query.filter_by(email=cleaned["email"]).first() is not None:
        errors["email"] = "A user with this email already exists."

    if cleaned["role"] not in ROLES:
        errors["role"] = "Choose a valid role."

    if len(cleaned["password"]) < PASSWORD_MIN_LENGTH:
        errors["password"] = f"Password must be at least {PASSWORD_MIN_LENGTH} characters."

    return cleaned, errors


@bp.route("/")
@permission_required("manage_users")
def list_users():
    users = User.query.order_by(User.role, User.name).all()
    return render_template("users/list.html", users=users)


@bp.route("/new", methods=["GET", "POST"])
@permission_required("manage_users")
def new_user():
    form = {"name": "", "email": "", "role": "staff"}
    errors = {}

    if request.method == "POST":
        form, errors = validate_new_user(request.form)
        if not errors:
            user = User(name=form["name"], email=form["email"], role=form["role"])
            user.set_password(form["password"])
            db.session.add(user)
            db.session.commit()
            record("user_created", f"user {user.id} ({user.role})", user=current_user)
            flash(f"User {user.email} created.", "success")
            return redirect(url_for("users.list_users"))

    status = 400 if errors else 200
    return render_template("users/new.html", form=form, errors=errors, roles=ROLES), status
