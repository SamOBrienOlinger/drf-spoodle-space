"""Isolated test-only settings for the dependency modernization candidate."""
import os
from .test_environment import require_test_database
require_test_database(os.environ, required=True)

from .modernization_settings import *
require_test_database(os.environ, required=True)
from .test_settings import (
    SECRET_KEY, DATABASES, MEDIA_ROOT, PASSWORD_HASHERS,
    ALLOWED_HOSTS, EMAIL_BACKEND,
)

STORAGES = dict(STORAGES)
STORAGES["default"] = {"BACKEND": "django.core.files.storage.FileSystemStorage"}
# Existing tests use synthetic usernames; avoid sharing an external rate-limit cache.
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
