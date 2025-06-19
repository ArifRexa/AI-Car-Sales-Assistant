# talk_to_human/tests/test_serializers.py
import pytest
from talk_to_human.serializers import (
    ChatRequestSerializer, DepartmentSerializer, DepartmentEmployeeSerializer, TalkToHumanBookingsSerializer, TalkToHumanBookingsUpdateSerializer
)
from talk_to_human.tests.factories import DepartmentFactory, DealerFactory, TalkToHumanBookingsFactory
from authentication.models import Dealer
from authentication.models import User, Dealer, Customer
from talk_to_human.models import Department, DepartmentEmployee, TalkToHumanBookings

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
class TestTalkToHumanSerializers:
    def test_chat_request_serializer_valid(self):
        data = {
            "message": "I need help with my account",
            "customer_email": "customer@example.com",
            "dealer_id": 1
        }
        serializer = ChatRequestSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.validated_data["message"] == data["message"]
        assert serializer.validated_data["customer_email"] == data["customer_email"]
        assert serializer.validated_data["dealer_id"] == data["dealer_id"]

    def test_chat_request_serializer_invalid_dealer_id(self):
        data = {
            "message": "I need help",
            "customer_email": "",
            "dealer_id": "invalid"  # Non-integer value
        }
        serializer = ChatRequestSerializer(data=data)
        assert not serializer.is_valid()
        assert "dealer_id" in serializer.errors
        assert "A valid integer is required" in str(serializer.errors["dealer_id"])

    def test_department_serializer_create(self):
        dealer = DealerFactory()
        data = {
            "department_name": "Support",
            "department_email": "support@example.com",
            "employees": [
                {"name": "Jane Doe", "routing_type": "MOBILE", "phone_number": "+12345678902"}
            ]
        }
        serializer = DepartmentSerializer(data=data, context={'request': None})
        assert serializer.is_valid()
        department = serializer.save(dealer=dealer)
        assert department.department_name == "Support"
        assert department.employees.count() == 1
        assert department.employees.first().name == "Jane Doe"

    def test_department_employee_serializer_invalid_phone(self):
        department = DepartmentFactory()
        data = {
            "name": "John Doe",
            "routing_type": "MOBILE",
            "phone_number": "123"  # Invalid format
        }
        serializer = DepartmentEmployeeSerializer(data=data, context={'department': department})
        assert not serializer.is_valid()
        assert "phone_number" in serializer.errors

    def test_talk_to_human_bookings_serializer(self):
        booking = TalkToHumanBookingsFactory()
        serializer = TalkToHumanBookingsSerializer(booking)
        assert serializer.data["dealer"] == str(booking.dealer)
        assert serializer.data["customer"]["email"] == booking.customer.email
        assert serializer.data["is_talked"] is False

    def test_talk_to_human_bookings_update_serializer(self):
        booking = TalkToHumanBookingsFactory(is_talked=False)
        data = {"is_talked": True}
        serializer = TalkToHumanBookingsUpdateSerializer(booking, data=data, partial=True)
        assert serializer.is_valid()
        serializer.save()
        booking.refresh_from_db()
        assert booking.is_talked is True