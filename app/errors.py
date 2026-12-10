"""Error pages."""

from flask import g, render_template

from app.extensions import db


def register_error_handlers(app):
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        # Undo any half-finished database change so the next request starts clean.
        db.session.rollback()
        # Rendered without context processors so it works when the database fails (DEF-B03).
        return app.jinja_env.get_template("errors/500.html").render(
            request_id=g.get("request_id", "-")
        ), 500
