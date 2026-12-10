"""Read-only, secret-free readiness probe for a deliberately selected deployment."""
import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections
from django.db.migrations.executor import MigrationExecutor


def configuration_errors(config, environ):
    errors = []
    if config.DEBUG:
        errors.append("DEBUG must be disabled")
    if not environ.get("SECRET_KEY"):
        errors.append("SECRET_KEY is not configured")
    if not environ.get("DATABASE_URL"):
        errors.append("DATABASE_URL is not configured")
    if config.DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
        errors.append("The default database must be PostgreSQL")
    if not environ.get("CLOUDINARY_URL"):
        errors.append("CLOUDINARY_URL is not configured")
    storage_config = getattr(config, "STORAGES", None)
    media_backend = (storage_config or {}).get("default", {}).get("BACKEND") or getattr(config, "DEFAULT_FILE_STORAGE", None)
    if media_backend != "cloudinary_storage.storage.MediaCloudinaryStorage":
        errors.append("Cloudinary must be the configured media storage")
    if not (config.JWT_AUTH_SECURE and config.CSRF_COOKIE_SECURE and config.SESSION_COOKIE_SECURE):
        errors.append("JWT, CSRF and session cookies must require HTTPS")
    if config.JWT_AUTH_SAMESITE != "Lax":
        errors.append("First-party JWT authentication must use SameSite=Lax")
    if not config.REST_USE_JWT or not config.JWT_AUTH_COOKIE or not config.JWT_AUTH_REFRESH_COOKIE:
        errors.append("JWT cookie authentication must be configured")
    return errors


class Command(BaseCommand):
    help = "Check configuration, PostgreSQL connectivity and migrations without revealing credentials."
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument("--check-cloudinary", action="store_true",
                            help="Also make a read-only authenticated Cloudinary Admin API ping.")

        parser.add_argument("--pre-migration-check", action="store_true",
                            help="Read-only inspection before an explicitly approved release migration; pending migrations are reported, not applied.")

    def handle(self, *args, **options):
        failures = configuration_errors(settings, os.environ)
        if failures:
            raise CommandError("; ".join(failures))
        self.stdout.write(self.style.SUCCESS("Required production configuration is present."))
        try:
            with connections["default"].cursor() as cursor:
                cursor.execute("SELECT 1")
                if cursor.fetchone() != (1,):
                    raise RuntimeError("Unexpected database probe result")
            executor = MigrationExecutor(connections["default"])
            pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        except Exception:
            raise CommandError("PostgreSQL connection or migration inspection failed.") from None
        if pending and not options["pre_migration_check"]:
            raise CommandError("Unapplied migrations exist; inspect before release.")
        self.stdout.write(self.style.SUCCESS("PostgreSQL reachable."))
        if pending:
            self.stdout.write("Pending migrations: " + ", ".join(
                migration.app_label + "." + migration.name for migration, _ in pending))
        else:
            self.stdout.write("No pending migrations.")
        if options["check_cloudinary"]:
            try:
                from cloudinary import api
                result = api.ping()
                if result.get("status") != "ok":
                    raise RuntimeError("Unexpected ping result")
            except Exception:
                raise CommandError("Cloudinary authenticated connectivity check failed.") from None
            self.stdout.write(self.style.SUCCESS("Cloudinary authenticated API reachable."))
        else:
            self.stdout.write("Cloudinary connectivity not tested; use --check-cloudinary.")
        if options["pre_migration_check"]:
            self.stdout.write("Pre-migration probe passed; this is not final readiness or backup verification.")
        else:
            self.stdout.write("Readiness probe passed; browser/auth/upload verification is still required.")
