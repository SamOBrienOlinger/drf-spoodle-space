"""Fail closed before importing settings that could select hosted services."""
from urllib.parse import urlparse
from django.core.exceptions import ImproperlyConfigured


def require_test_database(environ, *, e2e=False, required=False):
    if "DYNO" in environ or environ.get("DATABASE_URL"):
        raise ImproperlyConfigured("Test settings reject Heroku and DATABASE_URL.")
    if e2e and environ.get("SPOODLE_E2E") != "1":
        raise ImproperlyConfigured("Browser tests require SPOODLE_E2E=1.")
    raw = environ.get("TEST_DATABASE_URL", "")
    if not raw and not (required or e2e):
        return
    try:
        url = urlparse(raw)
        allowed = (url.scheme in ("postgres", "postgresql")
                   and url.hostname in ("127.0.0.1", "localhost")
                   and url.path == "/spoodle_test" and not url.query
                   and not url.fragment and url.port in (None, 5432))
    except ValueError:
        allowed = False
    if not allowed:
        raise ImproperlyConfigured("Tests require local spoodle_test PostgreSQL.")
