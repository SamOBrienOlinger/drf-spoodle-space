from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from django.urls import Resolver404, resolve

from .test_environment import require_test_database


class TestEnvironmentIsolationTests(SimpleTestCase):
    def setUp(self):
        self.safe = {
            "SPOODLE_E2E": "1",
            "TEST_DATABASE_URL": "postgres://postgres:postgres@127.0.0.1:5432/spoodle_test",
        }

    def test_explicit_local_postgres_allowed(self):
        require_test_database(self.safe, e22=False) if False else require_test_database(self.safe, e2e=True)

    def test_hosted_and_misdirected_databases_rejected(self):
        for url in (
            "postgres://postgres@database.example/spoodle_test",
            "postgres://postgres@localhost/production",
            "sqlite:///spoodle_test",
            "postgres://postgres@localhost/spoodle_test?host=database.example",
            "postgres://postgres@localhost:5433/spoodle_test",
            "postgres://postgres@localhost:invalid/spoodle_test",
            "",
        ):
            with self.subTest(url=url), self.assertRaises(ImproperlyConfigured):
                require_test_database(dict(self.safe, TEST_DATABASE_URL=url), e2e=True)

    def test_missing_opt_in_heroku_or_production_url_rejected(self):
        for updates in (
            {"SPOODLE_E2E": "0"}, {"DYNO": "web.1"},
            {"DYNO": ""}, {"DATABASE_URL": "postgres://production.invalid/db"},
        ):
            with self.subTest(keys=list(updates)), self.assertRaises(ImproperlyConfigured):
                require_test_database(dict(self.safe, **updates), e2e=True)

    def test_production_urlconf_has_no_test_media(self):
        with self.assertRaises(Resolver404):
            resolve("/media/synthetic.png", urlconf="spoodle_space.urls")
