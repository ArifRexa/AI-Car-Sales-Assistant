# inventory/tests/test_views.py
import pytest
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from inventory.models import DealerVehicleInventoryFile, VehicleDetails
from inventory.tests.factories import (
    UserFactory, DealerFactory, DealerVehicleInventoryFileFactory, VehicleDetailsFactory
)
from authentication.tests.utils import disable_signals
from authentication.models import User, Dealer
from django.urls import reverse
from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import date
import re

@pytest.fixture(scope="function")
def clean_db():
    """Clear database before and after each test."""
    User.objects.all().delete()
    Dealer.objects.all().delete()
    DealerVehicleInventoryFile.objects.all().delete()
    VehicleDetails.objects.all().delete()
    yield
    User.objects.all().delete()
    Dealer.objects.all().delete()
    DealerVehicleInventoryFile.objects.all().delete()
    VehicleDetails.objects.all().delete()

@pytest.mark.django_db
@pytest.mark.usefixtures("clean_db")
class TestInventoryViews(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = UserFactory(user_type="dealer")
        self.dealer = DealerFactory(user=self.user)
        self.vehicle = VehicleDetailsFactory(dealer=self.dealer)
        self.inventory_file = DealerVehicleInventoryFileFactory(dealer=self.dealer)

    @disable_signals()
    @patch("inventory.views.run_vehicle_inventory_agent_executor")
    def test_car_sales_assistant_api_view(self, mock_run_agent):
        mock_run_agent.return_value = "Cars listed"
        url = reverse("inventory:car_sale_chat")
        data = {
            "message": "List available cars",
            "email": "test@example.com",
            "dealer_id": str(self.dealer.id)
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["response"] == "Cars listed"
        mock_run_agent.assert_called_once_with(data["message"], data["email"], data["dealer_id"])

    @disable_signals()
    def test_car_sales_assistant_api_view_invalid_data(self):
        url = reverse("inventory:car_sale_chat")
        data = {"message": "", "email": "", "dealer_id": ""}
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "error" in response.data

    @disable_signals()
    @patch("inventory.views.extract_text_from_excel")
    @patch("inventory.views.process_text_to_dict")
    def test_dealer_inventory_file_upload_authenticated(self, mock_process, mock_extract):
        mock_extract.return_value = "extracted text"
        mock_process.return_value = [
            {
                "vin": "VIN12345678901234",
                "stock_id": "STK001",
                "brand": "Honda",
                "model": "Civic",
                "year": 2021,
                "mileage": 20000,
                "price": "18000.00",
                "date_in": "2023-01-01"
            }
        ]
        self.client.force_authenticate(user=self.user)
        url = reverse("inventory:dealer_upload_inventory")
        data = {
            "inventory_file": SimpleUploadedFile("test.xlsx", b"file_content", content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        }
        response = self.client.post(url, data, format="multipart")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] == "1 vehicle(s) created in the inventory."
        assert DealerVehicleInventoryFile.objects.filter(dealer=self.dealer).exists()
        assert VehicleDetails.objects.filter(dealer=self.dealer, vin="VIN12345678901234").exists()

    @disable_signals()
    def test_dealer_inventory_file_upload_unauthenticated(self):
        url = reverse("inventory:dealer_upload_inventory")
        data = {
            "inventory_file": SimpleUploadedFile("test.xlsx", b"file_content", content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        }
        response = self.client.post(url, data, format="multipart")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @disable_signals()
    def test_dealer_inventory_file_delete(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("inventory:dealer_delete_inventory", kwargs={"file_id": self.inventory_file.id})
        response = self.client.delete(url)
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not DealerVehicleInventoryFile.objects.filter(id=self.inventory_file.id).exists()

    @disable_signals()
    def test_dealer_inventory_file_delete_not_found(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("inventory:dealer_delete_inventory", kwargs={"file_id": 999})
        response = self.client.delete(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND

    @disable_signals()
    def test_dealer_inventory_api_list(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("inventory:dealer_inventory-list")
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1
        assert response.data["results"][0]["vin"] == self.vehicle.vin

    @disable_signals()
    def test_dealer_inventory_api_create(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("inventory:dealer_inventory-list")
        data = {
            "vin": "VIN98765432101234",
            "stock_id": "STK002",
            "brand": "Ford",
            "model": "Mustang",
            "year": 2022,
            "mileage": 15000,
            "price": 25000.00
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert VehicleDetails.objects.filter(vin="VIN98765432101234").exists()

    @disable_signals()
    def test_dealer_vehicle_inventory_view(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("inventory:dealer-vehicle-inventory")
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1
        assert response.data["results"][0]["vin"] == self.vehicle.vin

    @disable_signals()
    def test_dealer_vehicle_inventory_view_filters(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("inventory:dealer-vehicle-inventory") + "?brand=Toyota&sort_by=-year"
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1
        assert response.data["results"][0]["brand"] == "Toyota"

    @disable_signals()
    def test_dealer_vehicle_inventory_file_view(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("inventory:dealer-vehicle-inventory-files")
        response = self.client.get(url, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1
        # Check base filename using regex to ignore random suffix
        assert re.match(r"test_\w+\.xlsx$", response.data["results"][0]["file_name"])