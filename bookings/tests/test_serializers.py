# bookings/tests/test_serializers.py
import pytest
from bookings.models import TestDrive
from bookings.serializer import TestDriveSerializer
from bookings.tests.factories import TestDriveFactory
from authentication.tests.utils import disable_signals
from authentication.models import User, Customer, Dealer
from inventory.models import VehicleDetails
from datetime import datetime

@pytest.fixture(scope="function")
def clean_db():
    """Clear database before and after each test."""
    User.objects.all().delete()
    Customer.objects.all().delete()
    Dealer.objects.all().delete()
    VehicleDetails.objects.all().delete()
    TestDrive.objects.all().delete()
    yield
    User.objects.all().delete()
    Customer.objects.all().delete()
    Dealer.objects.all().delete()
    VehicleDetails.objects.all().delete()
    TestDrive.objects.all().delete()

@pytest.mark.django_db
@pytest.mark.usefixtures("clean_db")
class TestBookingsSerializers:
    @disable_signals()
    def test_test_drive_serializer(self):
        test_drive = TestDriveFactory()
        serializer = TestDriveSerializer(test_drive)
        assert serializer.data["id"] == test_drive.id
        # Normalize datetime for comparison
        assert datetime.fromisoformat(serializer.data["start_at"].replace("Z", "+00:00")) == test_drive.start_at
        assert serializer.data["booking_status"] == test_drive.booking_status
        assert datetime.fromisoformat(serializer.data["created_at"].replace("Z", "+00:00")) == test_drive.created_at
        assert "customer" in serializer.data
        assert serializer.data["customer"]["email"] == test_drive.customer.email
        # Skip name assertion unless Customer model has name field
        # If Customer has name, uncomment: assert serializer.data["customer"]["name"] == test_drive.customer.name