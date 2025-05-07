# admin_dashboard/urls.py
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    AdminSupportTicketListView,
    AdminSupportTicketStatusUpdateView,
    AIPickedCallDurationAPIView,
    DealerOverviewDashboard,
    DealerViewSet,
    LastMonthDealersCountAPIView,
    TotalDealersCountAPIView,
)

app_name = "admin_dashboard"

router = DefaultRouter()
router.register("admin", DealerOverviewDashboard, basename="admin")
router.register("dealer", DealerViewSet, basename="dealer")

urlpatterns = [
    path(
        "dealers/total-count/",
        TotalDealersCountAPIView.as_view(),
        name="total-dealers-count",
    ),
    path(
        "dealers/last-month-count/",
        LastMonthDealersCountAPIView.as_view(),
        name="last-month-dealers-count",
    ),
    path(
        "calls/ai-picked-duration/",
        AIPickedCallDurationAPIView.as_view(),
        name="ai-picked-call-duration",
    ),
    # path("admin/dashboard/", AdminDashboard.as_view(), name="admin_dashboard"),
    # path("admin/dealer-overview/", DealerOverviewDashboavrd.as_view(), name="dealer_dashboard")
] + router.urls

urlpatterns = [
    path(
        "dealers/total-count/",
        TotalDealersCountAPIView.as_view(),
        name="total-dealers-count",
    ),
    path(
        "dealers/last-month-count/",
        LastMonthDealersCountAPIView.as_view(),
        name="last-month-dealers-count",
    ),
    path(
        "calls/ai-picked-duration/",
        AIPickedCallDurationAPIView.as_view(),
        name="ai-picked-call-duration",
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
    # path("admin/dashboard/", AdminDashboard.as_view(), name="admin_dashboard"),
    # path("admin/dealer-overview/", DealerOverviewDashboavrd.as_view(), name="dealer_dashboard")
] + router.urls
