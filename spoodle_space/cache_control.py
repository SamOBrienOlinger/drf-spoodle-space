"""Keep the directly reachable backend API out of browser/shared caches."""
from django.utils.cache import add_never_cache_headers


# These are the backend's root API namespaces, not the frontend's /api proxy.
# Match the first segment so slash redirects and unresolved nested API routes
# are protected as well as successful views, without changing static caching.
API_NAMESPACES = frozenset({
    "csrf", "dj-rest-auth", "api-auth", "profiles", "posts", "comments",
    "likes", "followers", "dogprofiles", "doghealth", "dogdanger",
})


class ApiNoCacheMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        namespace = request.path_info.lstrip("/").split("/", 1)[0]
        if not namespace or namespace in API_NAMESPACES:
            add_never_cache_headers(response)
        return response
