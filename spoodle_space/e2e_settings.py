"""Explicitly isolated browser and HTTP E2E settings; never use in production."""
import os
from .test_environment import require_test_database
require_test_database(os.environ, e2e=True)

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
