from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.renderers import JSONRenderer
from django.conf import settings
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET


@require_GET
@never_cache
def csrf_token(request):
    # Available even with an expired JWT. Only a CSRF token is returned; the
    # access and refresh cookies are never read or exposed by this endpoint.
    return JsonResponse({'csrfToken': get_token(request)})


@api_view()
def root_route(request):
    return Response({"message": "Welcome to Spoodle Space! The Spoodliest & Cockapoopy Space you're ever going to sniff out. Our community is all about sharing ways of enjoying long ludicrous lives with the lovliest little furry fellas on Earth, possibly the Universe"})


@api_view(['POST'])
def logout_route(request):
    response = Response()
    response.set_cookie(
        key=settings.JWT_AUTH_COOKIE,
        value='',
        httponly=True,
        expires='Thu, 01 Jan 1970 00:00:00 GMT',
        max_age=0,
        samesite=settings.JWT_AUTH_SAMESITE,
        secure=settings.JWT_AUTH_SECURE,
    )
    response.set_cookie(
        key=settings.JWT_AUTH_REFRESH_COOKIE,
        value='',
        httponly=True,
        expires='Thu, 01 Jan 1970 00:00:00 GMT',
        max_age=0,
        samesite=settings.JWT_AUTH_SAMESITE,
        secure=settings.JWT_AUTH_SECURE,
    )
    return response
