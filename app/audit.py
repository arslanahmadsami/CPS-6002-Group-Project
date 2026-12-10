"""Audit trail (R8.1) and safe logging of login emails (R8.2)."""

import logging

from flask import current_app

from app.extensions import db
from app.models import AuditEvent


def mask_email(email):
    """Hide most of an email for the log: 'priya.shah@lab.example' -> 'p***@lab.example'.

    Text without a proper '@' (for example a password typed into the email box)
    is hidden completely.
    """
    local, at_sign, domain = (email or "").partition("@")
    if not at_sign or not local or not domain:
        return "***"
    return f"{local[0]}***@{domain}"


def record(action, details="", user=None, level=logging.INFO):
    """Save an audit event in the database and write it to the log.

    Users are identified by id in the log, not by email (R8.2).
    """
    user_id = user.id if user is not None else None
    event = AuditEvent(action=action, details=details[:255], user_id=user_id)
    db.session.add(event)
    db.session.commit()
    who = f"user {user_id}" if user_id is not None else "anonymous"
    suffix = f": {details}" if details else ""
    current_app.logger.log(level, "AUDIT %s by %s%s", action, who, suffix)
    return event
