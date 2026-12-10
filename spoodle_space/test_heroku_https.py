"""The Heroku router's HTTPS header prevents redirect loops."""
import json
import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase, override_settings


class HerokuHttpsConfigurationTests(SimpleTestCase):
    def test_production_dyno_selects_https_redirect_and_router_header(self):
        environ = dict(os.environ, DYNO="web.1", SECRET_KEY="isolated-config-check-only",
                       DATABASE_URL="postgresql://fixture@127.0.0.1:5432/spoodle_test")
        environ.pop("DEV", None)
        result = subprocess.run([sys.executable, "-c",
            "import json; from spoodle_space import modernization_settings as s; "
            "print(json.dumps([s.DEBUG, s.SECURE_SSL_REDIRECT, s.SECURE_PROXY_SSL_HEADER]))"],
            env=environ, cwd=settings.BASE_DIR, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout), [False, True, ["HTTP_X_FORWARDED_PROTO", "https"]])

    @override_settings(ALLOWED_HOSTS=["testserver"], SECURE_SSL_REDIRECT=True,
                       SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"))
    def test_http_redirects_and_forwarded_https_serves_without_loop(self):
        response = self.client.get("/csrf/?probe=1")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "https://testserver/csrf/?probe=1")
        response = self.client.get("/csrf/", HTTP_X_FORWARDED_PROTO="https")
        self.assertEqual(response.status_code, 200)
        self.assertIn("csrfToken", response.json())
        self.assertTrue(response.cookies["csrftoken"]["secure"])
