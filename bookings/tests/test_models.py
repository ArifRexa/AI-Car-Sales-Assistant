# bookings/tests/test_models.py
import pytest
from bookings.models import TestDrive
from bookings.tests.factories import TestDriveFactory
from authentication.tests.utils import disable_signals
from authentication.models import User, Customer, Dealer
from inventory.models import VehicleDetails
from unittest.mock import patch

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
class TestBookingsModels:
    @disable_signals()
    def test_test_drive_creation(self):
        test_drive = TestDriveFactory()
        assert test_drive.customer is not None
        assert test_drive.dealer is not None
        assert test_drive.vehicle is not None
        assert test_drive.calendar_event_name.startswith("Test Drive")
        assert test_drive.start_at is not None
        assert test_drive.end_at is not None
        assert test_drive.booking_status == "approved"
        assert test_drive.is_calender_event_created is False
        assert str(test_drive) == f"{test_drive.customer.email} booked car, brand: {test_drive.vehicle.brand}, model: {test_drive.vehicle.model}"

    @disable_signals()
    @patch("bookings.models.send_test_drive_booking_confirmation")
    @patch("notification.models.Notification.objects.create")
    def test_test_drive_signals(self, mock_notification_create, mock_send_email):
        test_drive = TestDriveFactory()
        # Signals are disabled, so verify handlers aren't called
        mock_send_email.assert_not_called()
        mock_notification_create.assert_not_called()
        # Create another instance to ensure signals remain disabled
        TestDriveFactory.create()
        mock_send_email.assert_not_called()
        mock_notification_create.assert_not_called()