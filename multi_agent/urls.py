from . import views
from django.urls import path
# from asgiref.sync import sync_to_async

urlpatterns = [
    path(
        "v1/chat/",
        views.MultiAgentChatAPIView.as_view(),
        name="chat",
    ),
    # path(
    #     "v1/chat/",
    #     sync_to_async(views.MultiAgentChatAPIView.as_view()),
    #     name="chat",
    # ),
]
