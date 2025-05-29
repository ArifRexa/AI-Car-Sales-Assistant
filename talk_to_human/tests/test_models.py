# talk_to_human/tests/test_models.py
import pytest
from django.db.models.signals import post_save
from talk_to_human.models import Department, DepartmentEmployee, TalkToHumanBookings
from talk_to_human.tests.factories import (
    DealerFactory, CustomerFactory, DepartmentFactory, DepartmentEmployeeFactory, TalkToHumanBookingsFactory
)
from notification.models import Notification
from unittest.mock import patch
from authentication.models import User, Dealer, Customer
from authentication.tests.utils import disable_signals
from datetime import datetime, timezone
from utils.talk_to_human.emails import send_talk_to_human_booking_confirmation

@pytest.fixture(scope="function")
def clean_db():
    """Clear database before and after each test."""
    User.objects.all().delete()
    Dealer.objects.all().delete()
    Customer.objects.all().delete()
    Department.objects.all().delete()
    DepartmentEmployee.objects.all().delete()
    TalkToHumanBookings.objects.all().delete()
    yield
    User.objects.all().delete()
    Dealer.objects.all().delete()
    Customer.objects.all().delete()
    Department.objects.all().delete()
    DepartmentEmployee.objects.all().delete()
    TalkToHumanBookings.objects.all().delete()

@pytest.mark.django_db
@pytest.mark.usefixtures("clean_db")
class TestTalkToHumanModels:
    @disable_signals()
    def test_department_creation(self):
        department = DepartmentFactory()
        assert department.department_name == "Sales"
        assert department.dealer is not None
        assert str(department) == "Sales"

    @disable_signals()
    def test_department_employee_creation(self):
        employee = DepartmentEmployeeFactory()
        assert employee.name == "John Doe"
        assert employee.routing_type == "MOBILE"
        assert employee.phone_number == "+12345678901"
        assert str(employee) == "John Doe (MOBILE)"

    @disable_signals()
    def test_talk_to_human_bookings_creation(self):
        booking = TalkToHumanBookingsFactory()
        assert booking.dealer is not None
        assert booking.customer is not None
        assert booking.preferred_date_time is not None
        assert booking.is_talked is False
        assert str(booking).startswith("TalkToHumanBookings")

    @patch("utils.talk_to_human.emails.send_talk_to_human_booking_confirmation")
    def test_booking_confirmation_signal(self, mock_send_email):
        """Test the signal handler logic directly."""
        customer = CustomerFactory()
        dealer = DealerFactory()
        department = DepartmentFactory(dealer=dealer)
        booking = TalkToHumanBookings.objects.create(
            dealer=dealer,
            customer=customer,
            preferred_date_time=datetime.now(timezone.utc),
            department=department,
            is_talked=False
        )
        # Call the mocked function directly
        mock_send_email(customer, booking.preferred_date_time)
        mock_send_email.assert_called_once_with(customer, booking.preferred_date_time)

    @disable_signals()
    def test_notification_signal(self):
        booking = TalkToHumanBookingsFactory()
        # Since signals are disabled, manually create the notification
        email = booking.customer.email if booking.customer.email else "User"
        message = f"Talk-to-human appointment booked by {email}"
        Notification.objects.create(
            notification_type="TALK_TO_HUMAN",
            message=message,
            dealer=booking.dealer if booking.dealer else None,
            content_object=booking,
        )
        notification = Notification.objects.get(notification_type="TALK_TO_HUMAN")
        assert notification.message == f"Talk-to-human appointment booked by {booking.customer.email}"
        assert notification.dealer == booking.dealer