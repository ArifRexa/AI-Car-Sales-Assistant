from django.urls import path
from . import views

urlpatterns = [
    path(
        "v1/upload-faq-file",
        views.UploadFAQFileView.as_view(),
        name="upload_faq_file",
    ),
    # path(
    #     "v1/faq-agent-chat",
    #     views.FAQChatView.as_view(),
    #     name="faq_agent_chat",
    # ),
]
