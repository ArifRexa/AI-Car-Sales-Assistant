# technical_assistance/tests/test_serializers.py
import pytest
from technical_assistance.serializers import (
    CustomerSerializer, TechnicalVisitBookingSerializer, TechnicalVisitStatusUpdateSerializer
)
from technical_assistance.tests.factories import TechnicalVisitBookingFactory, CustomerFactory
from authentication.models import User, Dealer, Customer
from technical_assistance.models import TechnicalVisitBooking
from authentication.tests.utils import disable_signals

@pytest.fixture(scope="function")
def clean_db():
    """Clear database before and after each test."""
    User.objects.all().delete()
    Dealer.objects.all().delete()
    Customer.objects.all().delete()
    TechnicalVisitBooking.objects.all().delete()
    yield
    User.objects.all().delete()
    Dealer.objects.all().delete()
    Customer.objects.all().delete()
    TechnicalVisitBooking.objects.all().delete()

@pytest.mark.django_db
@pytest.mark.usefixtures("clean_db")
class TestTechnicalAssistanceSerializers:
    @disable_signals()
    def test_customer_serializer(self):
        customer = CustomerFactory()
        serializer = CustomerSerializer(customer)
        assert serializer.data["email"] == customer.email
        assert serializer.data["name"] == customer.name
        assert serializer.data["phone_number"] == customer.phone_number

    @disable_signals()
    def test_technical_visit_booking_serializer(self):
        booking = TechnicalVisitBookingFactory()
        serializer = TechnicalVisitBookingSerializer(booking)
        assert serializer.data["dealer"] == booking.dealer.id
        assert serializer.data["customer"]["email"] == booking.customer.email
        assert serializer.data["visit_reason"] == booking.visit_reason
        assert serializer.data["is_visited"] is False

    @disable_signals()
    def test_technical_visit_status_update_serializer(self):
        booking = TechnicalVisitBookingFactory(is_visited=False)
        data = {"is_visited": True}
        serializer = TechnicalVisitStatusUpdateSerializer(booking, data=data, partial=True)
        assert serializer.is_valid()
        serializer.save()
        booking.refresh_from_db()
        assert booking.is_visited is True

    @disable_signals()
    def test_technical_visit_status_update_serializer_invalid(self):
        booking = TechnicalVisitBookingFactory()
        data = {"is_visited": "invalid"}  # Invalid boolean
        serializer = TechnicalVisitStatusUpdateSerializer(booking, data=data, partial=True)
        assert not serializer.is_valid()
        assert "is_visited" in serializer.errors