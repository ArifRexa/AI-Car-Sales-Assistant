# bookings/tests/test_views.py
import pytest
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from bookings.models import TestDrive
from bookings.tests.factories import UserFactory, DealerFactory, TestDriveFactory
from authentication.tests.utils import disable_signals
from authentication.models import User, Customer, Dealer
from inventory.models import VehicleDetails
from django.urls import reverse
from datetime import datetime, timezone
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
class TestBookingsViews(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.dealer = DealerFactory()
        self.user = self.dealer.user  # Use dealer's user
        self.test_drive = TestDriveFactory(dealer=self.dealer)

    @disable_signals()
    def test_test_drive_api_view_get(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("bookings:test-drive")
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1
        assert response.data["results"][0]["id"] == self.test_drive.id
        assert response.data["results"][0]["customer"]["email"] == self.test_drive.customer.email

    @disable_signals()
    def test_test_drive_api_view_sort_by(self):
        self.client.force_authenticate(user=self.user)
        TestDriveFactory(dealer=self.dealer, start_at=datetime(2025, 6, 5, 10, 0, tzinfo=timezone.utc))
        url = reverse("bookings:test-drive") + "?sort_by=-start_at"
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 2
        assert response.data["results"][0]["start_at"] > response.data["results"][1]["start_at"]

    @disable_signals()
    def test_test_drive_api_view_filter_by_preferred_date_time(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("bookings:test-drive") + "?preferred_date_time=2025-06-04T12:00:00Z"
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 0  # No test drives after 12:00

