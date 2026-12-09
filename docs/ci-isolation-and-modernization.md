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
