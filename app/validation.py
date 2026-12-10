
"""Shared form validation helpers."""

from datetime import date, datetime


def clean_text(data, field):
    """Return a form value with surrounding whitespace removed."""
    return (data.get(field) or "").strip()


def check_length(errors, field, value, label, minimum, maximum):
    """Add an error for `field` if value is empty, too short or too long.

    minimum=0 means the field is optional.
    """
    if minimum > 0 and not value:
        errors[field] = f"{label} is required."
    elif len(value) < minimum:
        errors[field] = f"{label} must be at least {minimum} characters."
    elif len(value) > maximum:
        errors[field] = f"{label} must be at most {maximum} characters."

def parse_date(value):
    """Turn 'YYYY-MM-DD' into a date. Returns None if it is not a real date."""
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def parse_int(value):
    """Turn a form value into an int. Returns None if it is not a whole number."""
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def today():
    """Today's date. Kept in one place so tests can pass a fixed date instead."""
    return date.today()


