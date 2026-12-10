"""Laboratory Equipment and Maintenance Management System.

`create_app` is an "application factory": it builds a new Flask app each
time it is called. Tests use this to get a fresh app with test settings.
"""

from flask import Flask
from flask_login import current_user

from app.equipment import bp as equipment_bp
from app.extensions import csrf, db, login_manager
from app.faults import bp as faults_bp
from app.logging_setup import init_logging
from app.maintenance import bp as maintenance_bp
from config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    init_logging(app)
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app import models  # noqa: F401  (registers the tables with SQLAlchemy)
    from app.auth import bp as auth_bp
    from app.booking import bp as bookings_bp
    from app.errors import register_error_handlers
    from app.permissions import can
    from app.reports import bp as reports_bp
    from app.routes import bp as main_bp
    from app.seed import register_commands
    from app.status import bp as status_bp
    from app.users import bp as users_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(status_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(equipment_bp)
    app.register_blueprint(faults_bp)
    app.register_blueprint(maintenance_bp)
    app.register_blueprint(reports_bp)

    register_error_handlers(app)
    register_commands(app)

    @app.context_processor
    def permission_helper():
        """Lets templates show or hide links, e.g. {% if can('manage_users') %}."""
        return {"can": lambda action: can(current_user, action)}

    return app
