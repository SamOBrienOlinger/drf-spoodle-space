# CI isolation and modernization release gates

The production settings, production lockfile and migrations are not changed by
this work. The test-only settings reject DYNO, DATABASE_URL, non-loopback hosts,
non-test database names, unexpected ports and database URL options before
importing shared settings. The browser settings additionally require SPOODLE_E2E=1.
The candidate browser uses Django 5.2/dj-rest-auth 7 settings and local media,
never Cloudinary. Secure cookie flags remain unchanged in normal production
settings. The modernized candidate test configuration uses PostgreSQL only.

The direct backend security release checks are deliberately separate from the
functional tests. They check a hostile Origin with an otherwise valid synthetic
cookie and reject an invalid refresh cookie. A failure is an unresolved release
blocker: review JWT cookie CSRF enforcement, trusted origins, the actual proxy
contract and a browser CSRF token strategy before changing live authentication.
A successful direct request without CORS response headers is not a CSRF defense.
Do not bypass tests or relax cookies. No production service is contacted.

The Python candidate workflow may run on PR changes or pushes to this explicit
test branch. It records the resolved requirements and commit in an artifact and
reports the dependency audit separately; the candidate requirements are still
ranges and are not an approved production lock. Review exact versions, security
findings and migrations before promoting them. Do not deploy or migrate existing
hosted data on the basis of CI.

## Cookie authentication CSRF contract (coordinated frontend/backend change)

The APIView callback is normally CSRF-exempt. ApiCsrfViewMiddleware now enforces
Django's cookie/token verification on every unsafe DRF request, including login,
registration, refresh and logout, while preserving default Django CSRF behavior
for non-API views. The API additionally rejects hostile Origin/Referer and
cross-site/same-site Fetch Metadata, independent of CORS allowlists. A direct
API client must obtain the CSRF cookie and token from GET /csrf/ and send
X-CSRFToken with writes. The token response is not cacheable, works without a
valid JWT, and does not expose JWTs; production CSRF cookies are HttpOnly,
Secure and SameSite=Lax. The first-party Node proxy validates the browser's
external origin before translating it to the upstream origin. The frontend
fetches the token through /api/csrf/ before writes. Do not deploy the backend
alone against the old frontend. Verify both together on staging HTTPS,
including expired access tokens, refresh and logout. No database or media
migration is introduced.

## Dependency security remediation (10 December 2026)

The candidate lock is the exact Python 3.12 dependency snapshot from successful
integration run 48351420384, artifact 16305829900, backend c804a72. SHA-256:
3f73589c67b6249212423dade1a9a1a449521a626b5c9f95ec9ac9ceafa45a39.
This is a candidate-only pin; requirements.txt remains unchanged until
coordinated release approval. A complete audit of both locks is required before
promoting the new stack. The scanner runs independently of Django with no
production credentials or service access. Missing or incomplete audit reports
are failures, not zero findings. If the candidate has advisories, patch the
affected packages and repeat the integrated matrix. Legacy advisories must
be documented as retirement blockers; do not deploy the obsolete lock.

The first scan (frontend run 48594896253, audit artifact 16428536228) reported
201 advisory entries across 14 legacy packages and 45 entries across two
candidate packages: DRF 3.17.2 (3 entries) and Pillow 12.3.0 (42 entries).
Counts are raw scanner entries, not deduplicated CVEs or severity rankings.
The audit's fixed versions were DRF 3.18.2 and Pillow 13.0.0; this patch
updates both candidate pins and the candidate input ranges. Pillow is a
major-version change; require actual image validation, upload, download,
browser rendering, migration, ownership and CSRF tests before promotion.
The old production requirements remain unchanged. A new complete audit and
functional matrix must confirm the new lock; do not infer safety from pins.

## Deployment manifest promotion (draft release preparation)

The root requirements.txt now references the same exact audited package set as
requirements-modernization.lock. Python runtime selection is 3.12 (latest
available patch on the platform). The old requirements are archived as
requirements-legacy.txt for isolated historical tests only. manage.py, WSGI
and ASGI now default to modernization_settings; test commands must select
the appropriate isolated settings explicitly. Heroku's web process also
selects modern settings explicitly. Check any existing DJANGO_SETTINGS_MODULE
configuration before build-time collectstatic; it must not select the legacy
module. The release phase adds a read-only configuration/DB/Cloudinary probe
before migrations, and checks final DB migration state afterwards. A successful
probe is not evidence that a backup exists. Deploy only after confirming the
actual target app, verified PostgreSQL backup, migration rehearsal, runtime,
Cloudinary account and coordinated frontend/backend rollback plan. Release
phase migrations can change the database even if the subsequent release
fails; do not assume Heroku code rollback reverses schema changes.
