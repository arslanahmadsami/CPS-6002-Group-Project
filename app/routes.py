"""Pages that are not tied to one feature (home page, health check)."""

from flask import Blueprint, render_template
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/health")
def health():
    """Simple check that the app is running (used later by CI and load tests)."""
    return {"status": "ok"}


@bp.route("/health/ready")
def ready():
    """Readiness check: is the database reachable? Used by the reliability tests."""
    try:
        db.session.execute(text("SELECT COUNT(*) FROM equipment"))
    except SQLAlchemyError:
        db.session.rollback()
        return {"status": "unavailable", "database": "error"}, 503
    return {"status": "ok", "database": "ok"}
