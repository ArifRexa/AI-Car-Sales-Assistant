from django.urls import path
from . import views

urlpatterns = [
    path(
        "v1/chat/",
        views.MultiAgentChatAPIView.as_view(),
        name="chat",
    ),
]
