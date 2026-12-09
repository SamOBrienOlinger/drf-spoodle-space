"""Local-only browser-test URL routing for synthetic media.

The guarded e2e_settings module is the only settings module that selects
this URLconf. Never expose a production media directory through it.
"""
import os
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.urls import re_path
from django.views.static import serve
from .test_environment import require_test_database
from .urls import urlpatterns as application_urls

require_test_database(os.environ, e2e=True)
if os.environ.get("DJANGO_SETTINGS_MODULE") not in (
    "spoodle_space.e2e_settings", "spoodle_space.modernization_e2e_settings"
):
    raise ImproperlyConfigured("Media routes are available only in the isolated E2E server.")

urlpatterns = list(application_urls) + [
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]
