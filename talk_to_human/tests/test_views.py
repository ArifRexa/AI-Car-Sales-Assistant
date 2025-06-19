# talk_to_human/tests/test_views.py
import pytest
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from talk_to_human.models import TalkToHumanBookings, Department, DepartmentEmployee
from talk_to_human.tests.factories import (
    UserFactory, DealerFactory, CustomerFactory, DepartmentFactory, DepartmentEmployeeFactory, TalkToHumanBookingsFactory
)
from unittest.mock import patch
from django.urls import reverse
from datetime import datetime, timezone
from authentication.models import User, Dealer, Customer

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
class TestTalkToHumanViews(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.dealer = DealerFactory(user=self.user)
        self.customer = CustomerFactory()
        self.department = DepartmentFactory(dealer=self.dealer)
        self.employee = DepartmentEmployeeFactory(department=self.department)
        self.booking = TalkToHumanBookingsFactory(dealer=self.dealer, customer=self.customer, department=self.department)

    @patch("utils.talk_to_human.agents.talk_to_human_agent.run_talk_to_human_agent")
    def test_chat_api_view(self, mock_run_agent):
        mock_run_agent.return_value = "Booking created"
        url = reverse("talk_to_human:chat_api")
        data = {
            "message": "I need help",
            "customer_email": self.customer.email,
            "dealer_id": self.dealer.id
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["response"] == "Booking created"

    def test_talk_to_human_bookings_list_authenticated(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("talk_to_human:call_log_list")
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1, f"Expected 1 booking, got {len(response.data['results'])}"
        assert response.data["results"][0]["dealer"] == str(self.dealer)

    def test_talk_to_human_bookings_list_unauthenticated(self):
        url = reverse("talk_to_human:call_log_list")
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_talk_to_human_bookings_update(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("talk_to_human:talk-to-human-bookings-update", kwargs={"pk": self.booking.id})
        data = {"is_talked": True}
        response = self.client.patch(url, data, format="json")
        assert response.status_code == status.HTTP_200_OK
        self.booking.refresh_from_db()
        assert self.booking.is_talked is True

    def test_department_list_create(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("talk_to_human:department-list-create")
        data = {
            "department_name": "Support",
            "department_email": "support@example.com",
            "employees": [
                {"name": "Jane Doe", "routing_type": "MOBILE", "phone_number": "+1234567890"}
            ]
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["data"]["department_name"] == "Support"
        assert len(response.data["data"]["employees"]) == 1

    def test_department_detail_view(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("talk_to_human:department-detail-crud", kwargs={"id": self.department.id})
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["department_name"] == self.department.department_name

    def test_department_employee_create(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("talk_to_human:department-employee-create", kwargs={"department_id": self.department.id})
        data = {
            "name": "Alice Smith",
            "routing_type": "OFFICE",
            "phone_number": "+19876543210"
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["data"]["name"] == "Alice Smith"

    def test_department_employee_update_delete(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("talk_to_human:department-employee-detail", kwargs={"department_id": self.department.id, "employee_id": self.employee.id})
        data = {"phone_number": "+11122233344"}
        response = self.client.patch(url, data, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["phone_number"] == "+11122233344"

        response = self.client.delete(url, format="json")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not DepartmentEmployee.objects.filter(id=self.employee.id).exists()