"""Explicitly isolated browser and HTTP E2E settings; never use in production."""
import os
from urllib.parse import urlparse
from django.core.exceptions import ImproperlyConfigured

test_url = urlparse(os.environ.get("TEST_DATABASE_URL", ""))
if (os.environ.get("SPOODLE_E2E") != "1" or os.environ.get("DYNO")
        or test_url.hostname not in ("127.0.0.1", "localhost")
        or test_url.path != "/spoodle_test" or test_url.scheme not in ("postgres", "postgresql")):
    raise ImproperlyConfigured("E2E settings require an explicitly selected local spoodle_test PostgreSQL database.")

from .test_settings import *

# Test browser cookies on loopback HTTP; production cookie flags are tested separately.
JWT_AUTH_SECURE = False
CSRF_COOKIE_SECURE = False
SESSION_COOKIE_SECURE = False

# Test media is stored in this process's temporary MEDIA_ROOT. Use a full
# loopback URL for both ImageField and read-only related image serializers.
# Cloudinary defaults and production URL routing are never changed.
MEDIA_URL = 'http://127.0.0.1:8000/media/'
ROOT_URLCONF = 'spoodle_space.e2e_urls'
