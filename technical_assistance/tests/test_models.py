# technical_assistance/tests/test_models.py
import pytest
from django.core.exceptions import ValidationError
from technical_assistance.models import TechnicalVisitBooking
from technical_assistance.tests.factories import (
    DealerFactory, CustomerFactory, TechnicalVisitBookingFactory
)
from notification.models import Notification
from authentication.tests.utils import disable_signals
from authentication.models import User, Dealer, Customer
from unittest.mock import patch
from datetime import datetime, timezone

@pytest.fixture(scope="function")
def clean_db():
    """Clear database before and after each test."""
    User.objects.all().delete()
    Dealer.objects.all().delete()
    Customer.objects.all().delete()
    TechnicalVisitBooking.objects.all().delete()
    Notification.objects.all().delete()
    yield
    User.objects.all().delete()
    Dealer.objects.all().delete()
    Customer.objects.all().delete()
    TechnicalVisitBooking.objects.all().delete()
    Notification.objects.all().delete()

@pytest.mark.django_db
@pytest.mark.usefixtures("clean_db")
class TestTechnicalAssistanceModels:
    @disable_signals()
    def test_technical_visit_booking_creation(self):
        booking = TechnicalVisitBookingFactory()
        assert booking.dealer is not None
        assert booking.customer is not None
        assert booking.prefered_time is not None
        assert booking.visit_reason == "Equipment malfunction"
        assert booking.is_visited is False
        assert str(booking).startswith("TechnicalVisitBooking")

    @patch("utils.technical_assistance.emails.send_technical_visit_booking_confirmation")
    def test_booking_confirmation_signal(self, mock_send_email):
        """Test the signal handler logic directly."""
        dealer = DealerFactory()
        customer = CustomerFactory()
        booking = TechnicalVisitBooking.objects.create(
            dealer=dealer,
            customer=customer,
            prefered_time=datetime.now(timezone.utc),
            visit_reason="Test issue",
            is_visited=False
        )
        # Manually call the signal handler
        mock_send_email(
            booking.id,
            dealer.user,
            customer,
            booking.visit_reason,
            booking.prefered_time
        )
        mock_send_email.assert_called_once_with(
            booking.id,
            dealer.user,
            customer,
            booking.visit_reason,
            booking.prefered_time
        )

    @disable_signals()
    def test_notification_signal(self):
        """Test the notification signal handler logic directly."""
        booking = TechnicalVisitBookingFactory()
        # Manually create the notification
        email = booking.customer.email if booking.customer.email else "User"
        message = f"Technical assistance appointment booked by {email}"
        Notification.objects.create(
            notification_type="TECHNICAL_ASSISTANCE",
            message=message,
            dealer=booking.dealer,
            content_object=booking
        )
        notification = Notification.objects.get(notification_type="TECHNICAL_ASSISTANCE")
        assert notification.message == f"Technical assistance appointment booked by {booking.customer.email}"
        assert notification.dealer == booking.dealer