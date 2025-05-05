# admin_dashboard/urls.py
from django.urls import path
from .views import LastMonthDealersCountAPIView, AIPickedCallDurationAPIView, TotalDealersCountAPIView, AdminSupportTicketListView, AdminSupportTicketStatusUpdateView

app_name = 'admin_dashboard'

urlpatterns = [
    path('dealers/total-count/', TotalDealersCountAPIView.as_view(), name='total-dealers-count'),
    path('dealers/last-month-count/', LastMonthDealersCountAPIView.as_view(), name='last-month-dealers-count'),
    path('calls/ai-picked-duration/', AIPickedCallDurationAPIView.as_view(), name='ai-picked-call-duration'),
    path('support-tickets/', AdminSupportTicketListView.as_view(), name='admin-support-ticket-list'),
    path('support-tickets/<str:ticket_id>/status/', AdminSupportTicketStatusUpdateView.as_view(), name='admin-support-ticket-status-update'),
]
