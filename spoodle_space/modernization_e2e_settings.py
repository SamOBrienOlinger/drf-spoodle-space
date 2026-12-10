"""Modernized stack browser tests; no production services or settings changes."""
import os
from .test_environment import require_test_database
require_test_database(os.environ, e2e=True)

from .modernization_test_settings import *

# Only the disposable loopback HTTP server uses non-Secure cookies.
JWT_AUTH_SECURE = False
CSRF_COOKIE_SECURE = False
SESSION_COOKIE_SECURE = False
REST_AUTH = dict(REST_AUTH, JWT_AUTH_SECURE=False)
MEDIA_URL = "http://127.0.0.1:8000/media/"
ROOT_URLCONF = "spoodle_space.e2e_urls"
