from . import views
from django.urls import path

urlpatterns = [
    path(
        "v1/upload-faq-file",
        views.UploadFAQFileView.as_view(),
        name="upload_faq_file",
    ),
    path(
        "v1/delete-faq-file/<int:file_id>/",
        views.DeleteFAQFileView.as_view(),
        name="delete_faq_file",
    ),
    path("v1/update-faq-file/<int:file_id>/",
         views.UpdateFAQFileView.as_view(),
         name="update_faq_file",
    ),
    path("v1/faq-files-list/", 
         views.FAQFileListView.as_view(),
         name="faq_files_list",
    ),
    # path(
    #     "v1/faq-agent-chat",
    #     views.FAQChatView.as_view(),
    #     name="faq_agent_chat",
    # ),
]
