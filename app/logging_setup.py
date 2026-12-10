"""Logging: every request gets a short ID, and log lines are kept in a file.

The ID is added to each log line and sent back in the X-Request-ID header, so
an error seen by a user can be found in the log.
"""

import logging
import os
import uuid

from flask import g, has_request_context

LOG_FORMAT = "%(asctime)s %(levelname)s [%(request_id)s] %(message)s"


class RequestIdFilter(logging.Filter):
    def filter(self, record):
        record.request_id = g.get("request_id", "-") if has_request_context() else "-"
        return True


def init_logging(app):
    app.logger.setLevel(logging.INFO)

    @app.before_request
    def set_request_id():
        g.request_id = uuid.uuid4().hex[:8]

    @app.after_request
    def add_request_id_header(response):
        response.headers["X-Request-ID"] = g.get("request_id", "-")
        return response

    if app.config.get("LOG_TO_FILE"):
        log_file = app.config.get("LOG_FILE") or os.path.join(app.instance_path, "app.log")
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        handler = logging.FileHandler(log_file, encoding="utf-8")
        handler.setFormatter(logging.Formatter(LOG_FORMAT))
        handler.addFilter(RequestIdFilter())
        app.logger.addHandler(handler)
