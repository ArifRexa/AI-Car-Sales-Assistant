from django.urls import path
from . import consumers


websocket_urlpatterns = [
    path("ws/media-stream", consumers.MediaStreamConsumer.as_asgi()),
    #     path("ws/call-recordings/", consumers.AIAssistantBackgroundConsumer.as_asgi()),
    #     path("ws/test", consumers.TestConsumer.as_asgi()),
]
