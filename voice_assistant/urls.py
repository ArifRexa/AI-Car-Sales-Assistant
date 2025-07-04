from . import views
from rest_framework import routers
from django.urls import path, include
router = routers.DefaultRouter()


router.register("twilio", views.TwilioNumberViewSet, basename="twilio")
router.register("call-history", views.CallHistoryViewSet, basename="call-history")

urlpatterns = [
    path('preview-voice/', views.stream_voice, name='preview_voice'),
    path("", include(router.urls)),
    path("incoming-call", views.incoming_call),
    path("recording-events", views.recording_events),
    path("make-call", views.MakeCall.as_view(), name="make_call"),
    path(
        "call-status-callback", views.call_status_callback, name="call_status_callback"
    ),
    path(
        "forward-call-to-human/<str:number>",
        views.forward_call_to_human,
        name="forward_call_to_human",
    ),
    
    path(
        "handle-busy-call/<str:number>",
        views.handle_busy_call,
        name="handle_busy_call",
    ),
    # path(
    #     "available-twilio-numbers",
    #     views.TwilioAvailableNumber.as_view(),
    #     name="available_twilio_numbers",
    # ),
]
