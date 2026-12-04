"""Isolated SQLite database for local tests; never connects to imported data."""
from .settings import *  # noqa: F401,F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "test_amee.sqlite3"}}
SECURE_SSL_REDIRECT = False
