# admin_dashboard/urls.py
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    AdminSupportTicketListView,
    AdminSupportTicketStatusUpdateView,
    ChatHistoryView,
    DealerRegistrationCountView,
    DealerViewSet,
    AdminDashboard,
    ChatbotView,
    AdminSupportTicketDeleteView,
    NewsLetterViewSet
)

app_name = "admin_dashboard"

router = DefaultRouter()
router.register("dealer", DealerViewSet, basename="dealer")
router.register("news-letter", NewsLetterViewSet, basename="news-letter")


urlpatterns = [
    path('dealer-registration-source-count/', DealerRegistrationCountView.as_view(), name='dealer-registration-count'),

    path(
        "admin/",
        AdminDashboard.as_view(),
        name="admin",
    ),
    path(
        "support-tickets/",
        AdminSupportTicketListView.as_view(),
        name="admin-support-ticket-list",
    ),
    path(
        "support-tickets/<str:ticket_id>/status/",
        AdminSupportTicketStatusUpdateView.as_view(),
        name="admin-support-ticket-status-update",
    ),
    path(
        "support-tickets/<str:ticket_id>/delete/",
        AdminSupportTicketDeleteView.as_view(),
        name="admin-support-ticket-delete",
    ),

    path('sales-agent-admin-to-dealer/', ChatbotView.as_view(), name='chatbot'),
    path(
        "chat-history",
        ChatHistoryView.as_view(),
        name="chat_history",
    ),
] + router.urls
