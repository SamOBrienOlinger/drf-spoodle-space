"""Explicit release-gate checks; run separately so failures do not hide functional tests.

Only synthetic users and the test runner database are used. A failure identifies
an unresolved authentication risk, not permission to loosen security settings.
"""
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase


class DirectBackendSecurityReleaseChecks(APITestCase):
    def setUp(self):
        self.username = "security-fixture"
        self.password = "Isolated-security-fixture-only!27"
        get_user_model().objects.create_user(username=self.username, password=self.password)

    def test_invalid_refresh_cookie_rejected(self):
        client = APIClient(enforce_csrf_checks=True)
        client.cookies["my-refresh-token"] = "invalid-test-token"
        response = client.post("/dj-rest-auth/token/refresh/", {}, format="json", secure=True)
        self.assertIn(response.status_code, (400, 401, 403))
        self.assertFalse(response.cookies.get("my-app-auth"))

    def test_direct_backend_rejects_hostile_origin_with_valid_cookie(self):
        login = APIClient().post("/dj-rest-auth/login/", {
            "username": self.username, "password": self.password
        }, format="json", secure=True)
        self.assertEqual(login.status_code, 200)
        client = APIClient(enforce_csrf_checks=True)
        client.cookies["my-app-auth"] = login.cookies["my-app-auth"].value
        self.assertEqual(client.get("/dj-rest-auth/user/", secure=True).status_code, 200)
        response = client.post("/posts/", {"title": "Synthetic CSRF gate"},
                               format="json", secure=True,
                               HTTP_ORIGIN="https://unrelated.example",
                               HTTP_REFERER="https://unrelated.example/")
        self.assertIn(response.status_code, (401, 403),
                      "Direct backend accepted a hostile-origin authenticated write.")
