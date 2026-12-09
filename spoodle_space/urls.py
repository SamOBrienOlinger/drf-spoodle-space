from django.contrib import admin
from django.urls import path, include
from .views import root_route, logout_route, csrf_token

urlpatterns = [
    path('', root_route),
    path('csrf/', csrf_token),
    path('admin/', admin.site.urls),
    path('api-auth/', include('rest_framework.urls')),
    path('dj-rest-auth/logout/', logout_route),
    path('dj-rest-auth/', include('dj_rest_auth.urls')),
    path(
        'dj-rest-auth/registration/', include('dj_rest_auth.registration.urls')
    ),
    path('', include('profiles.urls')),
    path('', include('posts.urls')),
    path('', include('comments.urls')),
    path('', include('likes.urls')),
    path('', include('followers.urls')),

    path('', include('dogprofiles.urls')),
    path('', include('doghealth.urls')),
    path('', include('dogdanger.urls')),
]
