"""Release gates for real cookie/CSRF validation on both supported stacks."""
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase
from posts.models import Post


@override_settings(ALLOWED_HOSTS=["testserver"])
class DirectBackendSecurityReleaseChecks(APITestCase):
    origin = "https://testserver"

    def setUp(self):
        self.username = "security-fixture"
        self.password = "Isolated-security-fixture-only!27"
        get_user_model().objects.create_user(username=self.username, password=self.password)

    def new_client(self):
        return APIClient(enforce_csrf_checks=True)

    def csrf(self, client):
        response = client.get("/csrf/", secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertTrue(response.cookies["csrftoken"]["secure"])
        self.assertTrue(response.cookies["csrftoken"]["httponly"])
        self.assertEqual(response.cookies["csrftoken"]["samesite"], "Lax")
        return response.json()["csrfToken"]

    def write(self, client, path, data=None, *, origin=None, token=None, **extra):
        headers = {"HTTP_ORIGIN": self.origin if origin is None else origin, **extra}
        if token is not None:
            headers["HTTP_X_CSRFTOKEN"] = token
        return client.post(path, data or {}, format="json", secure=True, **headers)

    def login(self, client):
        response = self.write(client, "/dj-rest-auth/login/", {
            "username": self.username, "password": self.password
        }, token=self.csrf(client))
        self.assertEqual(response.status_code, 200)
        self.assertIn("my-app-auth", response.cookies)
        self.assertIn("my-refresh-token", response.cookies)
        return self.csrf(client)

    def assert_csrf_block(self, response):
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")

    def test_invalid_refresh_cookie_rejected_after_valid_csrf(self):
        client = self.new_client()
        token = self.csrf(client)
        client.cookies["my-refresh-token"] = "invalid-test-token"
        response = self.write(client, "/dj-rest-auth/token/refresh/", token=token)
        self.assertIn(response.status_code, (400, 401, 403))
        self.assertNotEqual(response.json().get("code"), "csrf_failed")
        self.assertFalse(response.cookies.get("my-app-auth"))

    def test_direct_backend_rejects_hostile_origin_with_valid_cookie_and_csrf(self):
        client = self.new_client()
        token = self.login(client)
        self.assertEqual(client.get("/dj-rest-auth/user/", secure=True).status_code, 200)
        count = Post.objects.count()
        for bad in ("https://unrelated.example", "https://testserver.attacker.example",
                    "http://testserver", "null", "https://testserver/"):
            with self.subTest(origin=bad):
                self.assert_csrf_block(self.write(client, "/posts/", {"title": "Synthetic CSRF gate"},
                    origin=bad, token=token))
        self.assertEqual(Post.objects.count(), count)

    def test_valid_cookie_is_not_enough_without_valid_csrf(self):
        client = self.new_client()
        token = self.login(client)
        count = Post.objects.count()
        for supplied in (None, "invalid-csrf-token"):
            self.assert_csrf_block(self.write(client, "/posts/", {"title": "Blocked"}, token=supplied))
        other = self.new_client()
        self.assert_csrf_block(self.write(client, "/posts/", {"title": "Blocked"}, token=self.csrf(other)))
        self.assertEqual(Post.objects.count(), count)
        self.assertEqual(self.write(client, "/posts/", {"title": "Allowed"}, token=token).status_code, 201)

    def test_hostile_referer_and_fetch_metadata_rejected_with_valid_token(self):
        client = self.new_client()
        token = self.login(client)
        self.assert_csrf_block(self.write(client, "/posts/", {"title": "Blocked"}, token=token,
            HTTP_REFERER="https://unrelated.example/"))
        for site in ("cross-site", "same-site"):
            self.assert_csrf_block(self.write(client, "/posts/", {"title": "Blocked"}, token=token,
                HTTP_SEC_FETCH_SITE=site))
        response = client.post("/posts/", {"title": "Referer fallback"}, format="json",
            secure=True, HTTP_REFERER=self.origin + "/feed", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 201)

    def test_authentication_endpoints_require_csrf_before_processing(self):
        client = self.new_client()
        for path in ("/dj-rest-auth/login/", "/dj-rest-auth/registration/",
                     "/dj-rest-auth/token/refresh/", "/dj-rest-auth/logout/"):
            self.assert_csrf_block(self.write(client, path))
        token = self.login(client)
        del client.cookies["my-app-auth"]
        self.assertEqual(client.get("/dj-rest-auth/user/", secure=True).status_code, 401)
        self.assert_csrf_block(self.write(client, "/dj-rest-auth/token/refresh/"))
        response = self.write(client, "/dj-rest-auth/token/refresh/", token=token)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(client.get("/dj-rest-auth/user/", secure=True).status_code, 200)
        self.assert_csrf_block(self.write(client, "/dj-rest-auth/logout/", origin="https://unrelated.example",
            token=self.csrf(client)))
        response = self.write(client, "/dj-rest-auth/logout/", token=self.csrf(client))
        self.assertIn(response.status_code, (200, 204))
        self.assertEqual(client.get("/dj-rest-auth/user/", secure=True).status_code, 401)

    def test_csrf_bootstrap_available_with_invalid_access_cookie(self):
        client = self.new_client()
        client.cookies["my-app-auth"] = "invalid-test-token"
        self.assertEqual(client.get("/dj-rest-auth/user/", secure=True).status_code, 401)
        self.assertTrue(self.csrf(client))
