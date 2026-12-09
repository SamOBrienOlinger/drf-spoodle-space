"""Django 5.2 / dj-rest-auth 7 compatibility candidate.

Only the explicitly selected CI job uses this settings module. The live
settings and locked dependencies remain unchanged pending migration review.
"""
from .settings import *

# Django 5.1+ replaces legacy storage settings with STORAGES.
STORAGES = {
    "default": {"BACKEND": DEFAULT_FILE_STORAGE},
    "staticfiles": {"BACKEND": STATICFILES_STORAGE},
}
del DEFAULT_FILE_STORAGE
del STATICFILES_STORAGE

# dj-rest-auth >= 3 reads its configuration from this dictionary.
REST_AUTH = {
    "USE_JWT": REST_USE_JWT,
    "JWT_AUTH_COOKIE": JWT_AUTH_COOKIE,
    "JWT_AUTH_REFRESH_COOKIE": JWT_AUTH_REFRESH_COOKIE,
    "JWT_AUTH_SECURE": JWT_AUTH_SECURE,
    "JWT_AUTH_HTTPONLY": True,
    "JWT_AUTH_SAMESITE": JWT_AUTH_SAMESITE,
    "USER_DETAILS_SERIALIZER": REST_AUTH_SERIALIZERS["USER_DETAILS_SERIALIZER"],
}

# Modern allauth requires account middleware and supports explicit login fields.
MIDDLEWARE = list(MIDDLEWARE)
MIDDLEWARE.insert(MIDDLEWARE.index("django.contrib.auth.middleware.AuthenticationMiddleware") + 1,
                  "allauth.account.middleware.AccountMiddleware")
ACCOUNT_LOGIN_METHODS = {"username"}
ACCOUNT_SIGNUP_FIELDS = ["username*", "email", "password1*", "password2*"]
ACCOUNT_EMAIL_VERIFICATION = "optional"
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

# Django 4+ requires scheme-qualified origins.
CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(CORS_ALLOWED_ORIGINS))
