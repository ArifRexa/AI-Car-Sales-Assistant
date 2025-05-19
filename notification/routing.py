from django.urls import path
from . import consumers


websocket_urlpatterns = [
    # path("ws/media-stream", consumers.MediaStreamConsumer.as_asgi()),
    path("ws/notification", consumers.NotificationConsumer.as_asgi()),
    # path("ws/media-stream/<str:call_sid>", consumers.MediaStreamConsumer.as_asgi()),
]
