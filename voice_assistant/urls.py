from django.urls import path
from . import views

urlpatterns = [
    path("incoming-call", views.incoming_call),
    path("recording-events", views.recording_events),
    path("make-call", views.make_call),
    path(
        "call-status-callback", views.call_status_callback, name="call_status_callback"
    ),
    path(
        "forward-call-to-human",
        views.forward_call_to_human,
        name="forward_call_to_human",
    ),
]
