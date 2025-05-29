# technical_assistance/tests/test_views.py
import pytest
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from technical_assistance.models import TechnicalVisitBooking
from technical_assistance.tests.factories import (
    UserFactory, DealerFactory, CustomerFactory, TechnicalVisitBookingFactory
)
from unittest.mock import patch
from django.urls import reverse
from datetime import datetime, timezone
from authentication.models import User, Dealer, Customer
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
class TestTechnicalAssistanceViews(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = UserFactory(user_type="dealer")
        self.dealer = DealerFactory(user=self.user)
        self.customer = CustomerFactory()
        self.booking = TechnicalVisitBookingFactory(dealer=self.dealer, customer=self.customer)

    @disable_signals()
    @patch("technical_assistance.views.run_appointment_chat_agent")  # Updated patch path
    def test_visit_booking_api_view(self, mock_run_agent):
        mock_run_agent.return_value = "Booking created"
        url = reverse("technical_assistance:book_visit")
        data = {
            "message": "Need technical visit",
            "customer_email": self.customer.email,
            "dealer_id": self.dealer.id
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["response"] == "Booking created"

    @disable_signals()
    @patch("technical_assistance.views.run_appointment_chat_agent")
    def test_visit_booking_api_view_invalid_dealer(self, mock_run_agent):
        url = reverse("technical_assistance:book_visit")
        data = {
            "message": "Need technical visit",
            "customer_email": self.customer.email,
            "dealer_id": 999  # Non-existent dealer
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Dealer with ID 999 not found" in response.data["error"]

    @disable_signals()
    def test_dealer_technical_visits_view_authenticated(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("technical_assistance:dealer-technical-visits")
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1
        assert response.data["results"][0]["dealer"] == self.dealer.id

    @disable_signals()
    def test_dealer_technical_visits_view_unauthenticated(self):
        url = reverse("technical_assistance:dealer-technical-visits")
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @disable_signals()
    def test_dealer_technical_visits_view_sorting(self):
        self.client.force_authenticate(user=self.user)
        TechnicalVisitBookingFactory(dealer=self.dealer, prefered_time=datetime(2025, 6, 9, tzinfo=timezone.utc))
        url = reverse("technical_assistance:dealer-technical-visits") + "?sort_by=prefered_time&order=asc"
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 2
        assert response.data["results"][0]["prefered_time"] < response.data["results"][1]["prefered_time"]

    @disable_signals()
    def test_dealer_technical_visits_view_invalid_sort(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("technical_assistance:dealer-technical-visits") + "?sort_by=invalid_field"
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    @disable_signals()
    def test_technical_visit_status_update_view(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("technical_assistance:technical-visit-status-update", kwargs={"id": self.booking.id})
        data = {"is_visited": True}
        response = self.client.patch(url, data, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["message"] == "Technical visit status updated successfully"
        self.booking.refresh_from_db()
        assert self.booking.is_visited

    @disable_signals()
    def test_technical_visit_status_update_view_unauthenticated(self):
        url = reverse("technical_assistance:technical-visit-status-update", kwargs={"id": self.booking.id})
        data = {"is_visited": True}
        response = self.client.patch(url, data, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @disable_signals()
    def test_technical_visit_status_update_view_invalid_id(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("technical_assistance:technical-visit-status-update", kwargs={"id": 999})
        data = {"is_visited": True}
        response = self.client.patch(url, data, format="json")
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Technical visit booking not found" in response.data["message"]

    @disable_signals()
    def test_technical_visit_status_update_view_invalid_data(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("technical_assistance:technical-visit-status-update", kwargs={"id": self.booking.id})
        data = {"is_visited": "invalid"}  # Invalid boolean
        response = self.client.patch(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "is_visited" in response.data["message"]