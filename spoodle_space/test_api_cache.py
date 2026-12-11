"""Cache-policy regression checks using synthetic accounts and local storage."""
from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, override_settings
from rest_framework.test import APIClient, APITestCase

from .cache_control import ApiNoCacheMiddleware


def assert_not_cached(test, response):
    directives = {item.strip() for item in response["Cache-Control"].split(",")}
    test.assertTrue({"private", "no-store", "no-cache", "max-age=0"} <= directives)
    test.assertIn("Expires", response)


@override_settings(ALLOWED_HOSTS=["testserver"])
class DirectApiCacheTests(APITestCase):
    origin = "https://testserver"
    password = "Synthetic-cache-test-only!38"

    @classmethod
    def setUpTestData(cls):
        get_user_model().objects.create_user(
            username="cache-fixture", password=cls.password,
        )

    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)

    def csrf(self):
        response = self.client.get("/csrf/", secure=True)
        self.assertEqual(response.status_code, 200)
        assert_not_cached(self, response)
        return response.json()["csrfToken"]

    def write(self, route, data=None):
        return self.client.post(
            route, data or {}, format="json", secure=True,
            HTTP_ORIGIN=self.origin, HTTP_X_CSRFTOKEN=self.csrf(),
        )

    def test_cookie_authenticated_account_and_auth_responses_are_not_cached(self):
        login = self.write("/dj-rest-auth/login/", {
            "username": "cache-fixture", "password": self.password,
        })
        self.assertEqual(login.status_code, 200)
        self.assertIn("my-app-auth", login.cookies)
        assert_not_cached(self, login)

        account = self.client.get("/dj-rest-auth/user/", secure=True)
        self.assertEqual(account.status_code, 200)
        self.assertEqual(account.json()["username"], "cache-fixture")
        assert_not_cached(self, account)

        refreshed = self.write("/dj-rest-auth/token/refresh/")
        self.assertEqual(refreshed.status_code, 200)
        assert_not_cached(self, refreshed)

        logout = self.write("/dj-rest-auth/logout/")
        self.assertIn(logout.status_code, (200, 204))
        assert_not_cached(self, logout)
        rejected = self.client.get("/dj-rest-auth/user/", secure=True)
        self.assertEqual(rejected.status_code, 401)
        assert_not_cached(self, rejected)

    def test_anonymous_account_and_invalid_login_are_not_cached(self):
        rejected = self.client.get("/dj-rest-auth/user/", secure=True)
        self.assertEqual(rejected.status_code, 401)
        assert_not_cached(self, rejected)
        invalid = self.write("/dj-rest-auth/login/", {
            "username": "cache-fixture", "password": "invalid-synthetic-password",
        })
        self.assertEqual(invalid.status_code, 400)
        assert_not_cached(self, invalid)

    def test_early_csrf_rejection_and_api_not_found_are_not_cached(self):
        rejected = self.client.post("/posts/", {}, format="json", secure=True)
        self.assertEqual(rejected.status_code, 403)
        self.assertEqual(rejected.json()["code"], "csrf_failed")
        assert_not_cached(self, rejected)
        missing = self.client.get("/dj-rest-auth/not-a-route/", secure=True)
        self.assertEqual(missing.status_code, 404)
        assert_not_cached(self, missing)

    def test_public_api_and_slash_redirect_are_not_cached(self):
        feed = self.client.get("/posts/", secure=True)
        self.assertEqual(feed.status_code, 200)
        assert_not_cached(self, feed)
        redirect = self.client.get("/posts", secure=True)
        self.assertEqual(redirect.status_code, 301)
        self.assertEqual(redirect["Location"], "/posts/")
        assert_not_cached(self, redirect)


class CacheBoundaryTests(SimpleTestCase):
    def test_server_error_response_keeps_body_status_and_cookies(self):
        response = HttpResponse("synthetic failure", status=500)
        response.set_cookie("fixture", "unchanged", httponly=True)
        response["Cache-Control"] = "public, max-age=3600"
        middleware = ApiNoCacheMiddleware(lambda request: response)
        result = middleware(RequestFactory().get("/posts/invalid/"))
        assert_not_cached(self, result)
        self.assertNotIn("public", result["Cache-Control"])
        self.assertEqual(result.status_code, 500)
        self.assertEqual(result.content, b"synthetic failure")
        self.assertEqual(result.cookies["fixture"].value, "unchanged")

    def test_static_and_non_api_responses_keep_their_cache_policy(self):
        for route in ("/static/app.js", "/postsomething"):
            with self.subTest(route=route):
                response = HttpResponse("synthetic asset")
                response["Cache-Control"] = "public, max-age=3600"
                middleware = ApiNoCacheMiddleware(lambda request: response)
                result = middleware(RequestFactory().get(route))
                self.assertEqual(result["Cache-Control"], "public, max-age=3600")
                self.assertNotIn("Expires", result)
