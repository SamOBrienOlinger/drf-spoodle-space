# Backend release and production service verification

## Status and scope

Existing runtime: Python 3.10, Django 3.2, DRF 3.12 and legacy authentication/storage dependencies. Python 3.10 and Django 3.2 are end-of-life; the current requirements are not a safe long-term production target. Preserve all existing data and authentication/username behavior. Do not upgrade the live database or deploy merely because this readiness PR exists.

This PR prevents accidental SQLite fallback on Heroku, requires PostgreSQL SSL there, selects Lax cookies for the first-party proxy, and adds a read-only service/configuration probe. The public direct API remains a separate security surface: the proxy's origin check is not a complete CSRF policy. Before public relaunch test all unsafe routes, login/logout/refresh, JWT CSRF controls, authorization, rate limits, privacy and cross-origin behavior. Review existing public read permissions on dog-health records explicitly rather than silently changing the existing product's access policy.

## Verify the actual Heroku deployment

Use the authenticated Heroku dashboard or CLI to establish the actual app name, release, stack, add-ons, config variable names and dyno state. Never paste secrets into a PR or log. Preserve the PostgreSQL add-on and take a verified backup before migrations. Inspect the Cloudinary account and confirm existing media URLs. Do not use a production account or upload production data in automated CI.

Suggested order, on staging first:

1. Select the existing PostgreSQL database and ensure SECRET_KEY, DATABASE_URL and CLOUDINARY_URL are configured. Confirm DEBUG is false, and the trusted backend hostname is allowed. Confirm the Django media backend is Cloudinary.
2. Use the new isolated Python 3.12/Django 5.2 candidate workflow and review its resolved dependency artifact before upgrading the runtime and package dependencies in a dedicated compatibility branch. Target Python 3.12 and Django 5.2 LTS (latest security patch), supported DRF, dj-rest-auth, allauth, SimpleJWT, Cloudinary SDK/storage, Pillow, Gunicorn, WhiteNoise and a single PostgreSQL driver. Move old auth settings into the modern REST_AUTH dictionary; add AccountMiddleware as required; migrate storage config to STORAGES; review CSRF_TRUSTED_ORIGINS syntax and custom logout/username behavior. Upgrade iteratively using isolated PostgreSQL migration and regression tests; generate and commit a resolved dependency lock after review. Do not replace old pins blindly or install both psycopg2 and psycopg2-binary.
3. Validate python manage.py check --deploy, test, makemigrations --check --dry-run, and showmigrations using isolated settings. Review and resolve security warnings, not just silence them. Back up the existing database before running release migrations on staging/production. Verify supported Heroku-24 or newer compatible stack.
4. Once migrations have been applied, run on the deliberately selected app:
   `heroku run --app <actual-backend-app> -- python manage.py production_readiness --check-cloudinary`
   This performs a SELECT 1, inspects pending migrations, checks required settings and makes a read-only authenticated Cloudinary ping. It does not expose config values, upload files, check browser cookies or prove write permissions.
5. Exercise the real frontend proxy against the isolated backend with PostgreSQL and synthetic accounts. Verify existing login and signup, cookie refresh, logout, text and image uploads, likes/comments/follows, permissions, dog records, rejection of malicious origins and invalid input, and error states. Use a distinct test Cloudinary environment for image upload integration; never write to production media in automated CI. Test multiple browsers and viewport sizes, then validate the live Heroku endpoints before any Cloudflare domain change.

## Important operational caveats

- The frontend uses /api/ on the same origin; the direct API need not accept credential-bearing requests from arbitrary origins. Configure only exact trusted origins and document any legitimate direct clients before changing CORS or CSRF.
- The Lax cookie default preserves first-party navigation. If a separate direct cross-site client exists, treat its compatibility as an explicit release blocker rather than setting SameSite=None automatically.
- A successful read-only Cloudinary ping is not proof of upload success. A successful DB probe is not proof that existing data is intact; inspect data with authorized, non-destructive checks.
- No production stack, database, secret, media or DNS change is made by this PR.
