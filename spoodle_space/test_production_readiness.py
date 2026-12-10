from types import SimpleNamespace

from django.core.management import get_commands
from django.test import SimpleTestCase
from spoodle_space.management.commands.production_readiness import configuration_errors


class ProductionReadinessConfigurationTests(SimpleTestCase):
    def config(self, **overrides):
        config = dict(
            DEBUG=False,
            DATABASES={"default": {"ENGINE": "django.db.backends.postgresql"}},
            DEFAULT_FILE_STORAGE="cloudinary_storage.storage.MediaCloudinaryStorage",
            JWT_AUTH_SECURE=True, CSRF_COOKIE_SECURE=True, SESSION_COOKIE_SECURE=True,
            JWT_AUTH_SAMESITE="Lax", REST_USE_JWT=True,
            JWT_AUTH_COOKIE="my-app-auth", JWT_AUTH_REFRESH_COOKIE="my-refresh-token",
        )
        config.update(overrides)
        return SimpleNamespace(**config)

    def test_command_is_registered(self):
        self.assertIn('production_readiness', get_commands())

    def test_valid_configuration(self):
        env = dict(SECRET_KEY="fixture", DATABASE_URL="fixture", CLOUDINARY_URL="fixture")
        self.assertEqual(configuration_errors(self.config(), env), [])

    def test_rejects_sqlite_missing_secrets_debug_and_insecure_cookies(self):
        errors = configuration_errors(self.config(
            DEBUG=True, DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3"}},
            DEFAULT_FILE_STORAGE="django.core.files.storage.FileSystemStorage",
            JWT_AUTH_SECURE=False, JWT_AUTH_SAMESITE="None"
        ), {})
        self.assertEqual(len(errors), 8)
        self.assertIn("The default database must be PostgreSQL", errors)

    def test_settings_errors_do_not_include_config_values(self):
        errors = configuration_errors(self.config(DEBUG=True), {
            "SECRET_KEY": "private-fixture-key", "DATABASE_URL": "private-fixture-db",
            "CLOUDINARY_URL": "private-fixture-cloud"
        })
        self.assertEqual(errors, ["DEBUG must be disabled"])
