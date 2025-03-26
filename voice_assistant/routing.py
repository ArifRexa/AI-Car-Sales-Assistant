from django.urls import path
from . import consumers, consumers_manual


websocket_urlpatterns = [
    # path("ws/media-stream/<str:call_sid>", consumers.MediaStreamConsumer.as_asgi()),
    path(
        "ws/media-stream/<str:call_sid>", consumers_manual.MediaStreamConsumer.as_asgi()
    ),
    #     path("ws/call-recordings/", consumers.AIAssistantBackgroundConsumer.as_asgi()),
    #     path("ws/test", consumers.TestConsumer.as_asgi()),
]
