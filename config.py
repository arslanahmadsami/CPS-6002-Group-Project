"""Application settings.

Values come from environment variables (loaded from a local .env file when
you use the `flask` command), so no secrets are stored in the repository.
"""

import os
import secrets


class Config:
    # If SECRET_KEY is not set, a random one is generated at start-up.
    # That is fine for local development: users are simply logged out
    # whenever the app restarts.
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

    # SQLite database file. A relative path like this is created inside
    # Flask's "instance" folder, which is git-ignored.
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///lab.db")

    # Session cookie: not readable by JavaScript (Flask's default) and not sent
    # with requests that come from other websites.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Keep log lines in instance/app.log (git-ignored). Set LOG_FILE to change the path.
    LOG_TO_FILE = True
    LOG_FILE = os.environ.get("LOG_FILE")

    TESTING = False


class TestConfig(Config):
    """Settings used by the automated tests."""

    TESTING = True
    # A fresh, empty database in memory for every test: fast, and it never
    # touches the real database file.
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    # CSRF tokens are switched off so tests can submit forms directly.
    # To test the CSRF protection itself, create the app with this set to True.
    WTF_CSRF_ENABLED = False
    # Tests check log lines with caplog instead of writing a file.
    LOG_TO_FILE = False
