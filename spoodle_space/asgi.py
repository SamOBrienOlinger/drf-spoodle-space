import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'spoodle_space.modernization_settings')

application = get_asgi_application()
