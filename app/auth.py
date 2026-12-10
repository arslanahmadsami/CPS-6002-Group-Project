"""Logging in and out (requirements R6.1, R6.3, R6.4, R6.6, R8.1 and R8.2)."""

import logging
from datetime import datetime, timedelta
from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.audit import mask_email, record
from app.extensions import db, login_manager
from app.models import User

bp = Blueprint("auth", __name__)

LOGIN_ERROR = "Invalid email or password"
LOCKED_ERROR = "This account is temporarily locked. Try again later."
MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15


def is_locked(user, now):
    return user.locked_until is not None and user.locked_until > now


def register_failed_login(user, now):
    """Count a wrong password; lock the account after MAX_FAILED_LOGINS in a row (R6.6)."""
    user.failed_logins += 1
    if user.failed_logins >= MAX_FAILED_LOGINS:
        user.failed_logins = 0
        user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
        record(
            "account_locked",
            f"user {user.id} for {LOCKOUT_MINUTES} minutes",
            level=logging.WARNING,
        )
    db.session.commit()


@login_manager.user_loader
def load_user(user_id):
    """Flask-Login calls this on each request to find the logged-in user."""
    return db.session.get(User, int(user_id))


def is_safe_redirect(target):
    """Only allow redirects to pages on this site.

    The login page accepts ?next=/some/page so users return to where they were.
    Without this check, an attacker could send a link that redirects to their
    own website after logging in (an "open redirect").
    """
    if not target or not target.startswith("/") or target.startswith("//"):
        return False
    if "\\" in target:
        return False
    parts = urlsplit(target)
    return not parts.scheme and not parts.netloc


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    error = None
    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        now = datetime.now()

        if user is not None and is_locked(user, now):
            # The password is not checked at all while the account is locked
            error = LOCKED_ERROR
            record("login_refused_locked", f"user {user.id}", level=logging.WARNING)
        elif user is None or not user.check_password(password):
            # Same message whether the email or the password was wrong, so the
            # page does not reveal which email addresses have accounts.
            error = LOGIN_ERROR
            record("failed_login", f"email={mask_email(email)}", level=logging.WARNING)
            if user is not None:
                register_failed_login(user, now)
        else:
            user.failed_logins = 0  # a successful login resets the count
            user.locked_until = None
            db.session.commit()
            login_user(user)
            record("login", user=user)
            flash(f"Welcome, {user.name}.", "success")
            next_page = request.args.get("next")
            if not is_safe_redirect(next_page):
                next_page = url_for("main.index")
            return redirect(next_page)

    status = 401 if error else 200
    return render_template("auth/login.html", error=error, email=email), status


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    record("logout", user=current_user)
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))
