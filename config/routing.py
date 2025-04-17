# Combine all WebSocket routes here.
from voice_assistant.routing import (
    websocket_urlpatterns as voice_assistant_websocket_urlpatterns,
)


# Combined all routing
websocket_urlpatterns = voice_assistant_websocket_urlpatterns
