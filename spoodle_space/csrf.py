"""Enforce CSRF on DRF writes, not just Django's non-exempt HTML views.

DRF APIView dispatch is csrf_exempt. Cookie JWT authentication and the refresh
endpoint therefore require an independent, fail-closed request check. Reuse
Django's CSRF cookie/token validation for both supported Django versions.
"""
from urllib.parse import urlsplit

from django.http import JsonResponse
from django.middleware.csrf import CsrfViewMiddleware
from rest_framework.views import APIView


SAFE_METHODS = ("GET", "HEAD", "OPTIONS", "TRACE")


def origin_of(value, *, origin_header=False):
    """Return a canonical origin, rejecting malformed or opaque values."""
    try:
        if not value or any(char.isspace() for char in value) or "\\" in value:
            return None
        parsed = urlsplit(value)
        if (parsed.scheme not in ("http", "https") or not parsed.hostname
                or parsed.username is not None or parsed.password is not None
                or parsed.fragment or (origin_header and (parsed.path or parsed.query))):
            return None
        port = parsed.port
        hostname = parsed.hostname.lower()
        if ":" in hostname:
            hostname = "[" + hostname + "]"
        default_port = 443 if parsed.scheme == "https" else 80
        return (parsed.scheme, hostname, port or default_port)
    except ValueError:
        return None


def _non_exempt_view(request, *args, **kwargs):
    raise AssertionError("CSRF marker must never be dispatched")


class ApiCsrfViewMiddleware(CsrfViewMiddleware):
    def process_view(self, request, callback, callback_args, callback_kwargs):
        cls = getattr(callback, "cls", None)
        is_api = isinstance(cls, type) and issubclass(cls, APIView)
        if not is_api or request.method in SAFE_METHODS:
            return super().process_view(request, callback, callback_args, callback_kwargs)

        request._spoodle_api_csrf = True
        expected = origin_of(request.scheme + "://" + request.get_host(), origin_header=True)
        origin = request.META.get("HTTP_ORIGIN")
        referer = request.META.get("HTTP_REFERER")
        fetch_site = request.META.get("HTTP_SEC_FETCH_SITE", "").lower()
        # Do not let a CORS or CSRF trusted-origin list authorize cross-origin
        # cookie-authenticated REST writes. The first-party proxy validates the
        # external origin and sends its own upstream origin, never raw X-Forwarded-*.
        if (expected is None or fetch_site in ("cross-site", "same-site")
                or (origin is not None and origin_of(origin, origin_header=True) != expected)
                or (referer is not None and origin_of(referer) != expected)):
            return self._reject(request, "REST request is not same-origin")

        # Django 3.2 checks HTTPS Referer rather than Origin. A validated explicit
        # same-origin Origin is equivalent evidence when the browser omits Referer.
        # Do not invent evidence when both headers are absent.
        if origin is not None and referer is None:
            request.META["HTTP_REFERER"] = request.scheme + "://" + request.get_host() + "/"

        return super().process_view(request, _non_exempt_view, callback_args, callback_kwargs)

    def _reject(self, request, reason):
        if getattr(request, "_spoodle_api_csrf", False):
            response = JsonResponse({"detail": "CSRF verification failed.", "code": "csrf_failed"}, status=403)
            response["Cache-Control"] = "private, no-store"
            return response
        return super()._reject(request, reason)
