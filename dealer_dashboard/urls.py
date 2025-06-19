from django.urls import path

from dealer_dashboard.dealer_view import DealerOverviewViewSet
from .views import (
    CardListView,
    DealerPublicProfileListView,
    DealerPublicProfileView,
    DealerSupportTicketCreateView,
    DealerSupportTicketRetrieveView,
    DealerSupportTicketListView,
    DealerSupportTicketUpdateView,
    DealerSupportTicketDeleteView,
    DealerProfileView,
    DealerVoiceChangeView,
    InvoiceListView,
    VehicleDetailsByVINView,
    CombinedBookingsView,
    TestDriveStatusUpdateView,
)
from rest_framework.routers import DefaultRouter

router = DefaultRouter()

router.register('overview', DealerOverviewViewSet, 'overview')

app_name = 'support'

urlpatterns = [
    path('tickets/create/', DealerSupportTicketCreateView.as_view(), name='ticket-create'),
    path('tickets/', DealerSupportTicketListView.as_view(), name='ticket-list'),
    path('tickets/<str:ticket_id>/', DealerSupportTicketRetrieveView.as_view(), name='ticket-retrieve'),
    path('tickets/<str:ticket_id>/update/', DealerSupportTicketUpdateView.as_view(), name='ticket-update'),
    path('tickets/<str:ticket_id>/delete/', DealerSupportTicketDeleteView.as_view(), name='ticket-delete'),
    path('profile/', DealerProfileView.as_view(), name='dealer-profile'),
    path('vehicles/vin/<str:vin>/', VehicleDetailsByVINView.as_view(), name='vehicle-details-by-vin'),
    path('invoices/', InvoiceListView.as_view(), name='invoice-list'),
    path('cards/', CardListView.as_view(), name='card-list'),
    path('public/<str:dealer_id>/profile/', DealerPublicProfileView.as_view(), name='public-profile'),
    path('public/profile/', DealerPublicProfileListView.as_view(), name='public-profile-list'),
    path('bookings/by-date/', CombinedBookingsView.as_view(), name='combined-bookings-by-date'),
    path('test-drive/<int:pk>/status/', TestDriveStatusUpdateView.as_view(), name='test-drive-status-update'),
    path('voice-change/', DealerVoiceChangeView.as_view(), name='dealer-voice-change'),

] + router.urls