"""Database tables for the Lab Equipment System.

Each class is one table. See docs/data-model.md for a diagram.
"""

from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db

# Allowed values, kept in one place so the features and the tests can use them.
ROLES = ("admin", "technician", "staff")
EQUIPMENT_STATUSES = ("available", "booked", "under_maintenance", "out_of_service")
BOOKING_STATUSES = ("active", "cancelled")
FAULT_SEVERITIES = ("low", "medium", "high", "critical")
FAULT_STATUSES = ("open", "in_progress", "resolved")
MAINTENANCE_STATUSES = ("scheduled", "in_progress", "completed", "cancelled")


class User(UserMixin, db.Model):
    """UserMixin adds what Flask-Login needs, e.g. is_authenticated and get_id()."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="staff")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    # Account lockout (R6.6)
    failed_logins = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.DateTime, nullable=True)

    bookings = db.relationship("Booking", back_populates="user")
    fault_reports = db.relationship("FaultReport", back_populates="reported_by")
    maintenance_tasks = db.relationship("MaintenanceTask", back_populates="technician")

    def set_password(self, password):
        """Store a salted hash of the password, never the password itself."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"


class Equipment(db.Model):
    __tablename__ = "equipment"

    id = db.Column(db.Integer, primary_key=True)
    asset_tag = db.Column(db.String(20), unique=True, nullable=False)  # e.g. MIC-001
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    location = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="available")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=datetime.now, onupdate=datetime.now
    )

    bookings = db.relationship(
        "Booking", back_populates="equipment", cascade="all, delete-orphan"
    )
    fault_reports = db.relationship(
        "FaultReport", back_populates="equipment", cascade="all, delete-orphan"
    )
    maintenance_tasks = db.relationship(
        "MaintenanceTask", back_populates="equipment", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Equipment {self.asset_tag} ({self.status})>"


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey("equipment.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    purpose = db.Column(db.String(200), nullable=False, default="")
    status = db.Column(db.String(20), nullable=False, default="active")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    equipment = db.relationship("Equipment", back_populates="bookings")
    user = db.relationship("User", back_populates="bookings")

    def __repr__(self):
        return f"<Booking {self.id} equipment={self.equipment_id} {self.start_time}>"


class FaultReport(db.Model):
    __tablename__ = "fault_reports"

    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey("equipment.id"), nullable=False)
    reported_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(20), nullable=False, default="medium")
    status = db.Column(db.String(20), nullable=False, default="open")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    resolved_at = db.Column(db.DateTime, nullable=True)

    equipment = db.relationship("Equipment", back_populates="fault_reports")
    reported_by = db.relationship("User", back_populates="fault_reports")

    def __repr__(self):
        return f"<FaultReport {self.id} {self.severity} ({self.status})>"


class MaintenanceTask(db.Model):
    __tablename__ = "maintenance_tasks"

    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey("equipment.id"), nullable=False)
    technician_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    description = db.Column(db.String(200), nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="scheduled")
    completed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    equipment = db.relationship("Equipment", back_populates="maintenance_tasks")
    technician = db.relationship("User", back_populates="maintenance_tasks")

    def __repr__(self):
        return f"<MaintenanceTask {self.id} due={self.due_date} ({self.status})>"


class AuditEvent(db.Model):
    """A lasting record of who did what and when (R8.1)."""

    __tablename__ = "audit_events"

    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(50), nullable=False)
    details = db.Column(db.String(255), nullable=False, default="")

    user = db.relationship("User")

    def __repr__(self):
        return f"<AuditEvent {self.action} by user {self.user_id}>"
