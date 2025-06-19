# inventory/tests/test_serializers.py
import pytest
from inventory.models import DealerVehicleInventoryFile, VehicleDetails, VehicleItemInventory
from inventory.serializers import (
    VehicleDetailsSerializer, UserInputSerializer, VehicleItemInventorySerializer,
    DealerVehicleInventoryFileUpload, NewUserInputSerializer, VehicleDetailsDashboardSerializer,
    DealerVehicleInventoryFileSerializer
)
from inventory.tests.factories import (
    DealerVehicleInventoryFileFactory, VehicleDetailsFactory, VehicleItemInventoryFactory
)
from authentication.tests.utils import disable_signals
from authentication.models import User, Dealer
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import datetime
import re

@pytest.fixture(scope="function")
def clean_db():
    """Clear database before and after each test."""
    User.objects.all().delete()
    Dealer.objects.all().delete()
    DealerVehicleInventoryFile.objects.all().delete()
    VehicleDetails.objects.all().delete()
    VehicleItemInventory.objects.all().delete()
    yield
    User.objects.all().delete()
    Dealer.objects.all().delete()
    DealerVehicleInventoryFile.objects.all().delete()
    VehicleDetails.objects.all().delete()
    VehicleItemInventory.objects.all().delete()

@pytest.mark.django_db
@pytest.mark.usefixtures("clean_db")
class TestInventorySerializers:
    @disable_signals()
    def test_vehicle_details_serializer(self):
        vehicle = VehicleDetailsFactory()
        serializer = VehicleDetailsSerializer(vehicle)
        assert serializer.data["vin"] == vehicle.vin
        assert serializer.data["brand"] == vehicle.brand
        assert serializer.data["model"] == vehicle.model
        assert serializer.data["year"] == vehicle.year
        assert serializer.data["mileage"] == vehicle.mileage
        assert serializer.data["price"] == float(vehicle.price)
        assert "dealer" in serializer.data

    @disable_signals()
    def test_user_input_serializer(self):
        data = {"message": "Show me available cars"}
        serializer = UserInputSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.validated_data == data

    @disable_signals()
    def test_vehicle_item_inventory_serializer(self):
        item = VehicleItemInventoryFactory()
        serializer = VehicleItemInventorySerializer(item)
        assert serializer.data["name"] == item.name
        assert serializer.data["code"] == item.code
        assert serializer.data["price"] == str(item.price)
        assert serializer.data["stock_quantity"] == item.stock_quantity

    @disable_signals()
    def test_dealer_vehicle_inventory_file_upload_serializer(self):
        data = {
            "inventory_file": SimpleUploadedFile("test.xlsx", b"file_content", content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        }
        serializer = DealerVehicleInventoryFileUpload(data=data)
        assert serializer.is_valid()
        assert "inventory_file" in serializer.validated_data

    @disable_signals()
    def test_new_user_input_serializer(self):
        data = {
            "message": "List cars",
            "email": "test@example.com",
            "dealer_id": "1"
        }
        serializer = NewUserInputSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.validated_data == data

    @disable_signals()
    def test_vehicle_details_dashboard_serializer(self):
        vehicle = VehicleDetailsFactory()
        serializer = VehicleDetailsDashboardSerializer(vehicle)
        assert serializer.data["stock_id"] == vehicle.stock_id
        # Normalize datetime for comparison
        serializer_dt = datetime.fromisoformat(serializer.data["created_date"].replace("Z", "+00:00"))
        expected_dt = vehicle.created_at
        assert serializer_dt == expected_dt
        assert serializer.data["brand"] == vehicle.brand
        assert serializer.data["vin"] == vehicle.vin
        assert serializer.data["model"] == vehicle.model
        assert int(float(serializer.data["mileage"])) == vehicle.mileage  # Convert string to int
        assert serializer.data["year"] == vehicle.year

    @disable_signals()
    def test_dealer_vehicle_inventory_file_serializer(self):
        inventory_file = DealerVehicleInventoryFileFactory()
        serializer = DealerVehicleInventoryFileSerializer(inventory_file)
        # Check base filename using regex to ignore random suffix
        assert re.match(r"test_\w+\.xlsx$", serializer.data["file_name"])
        # Normalize datetime for comparison
        serializer_dt = datetime.fromisoformat(serializer.data["created_date"].replace("Z", "+00:00"))
        expected_dt = inventory_file.created_at
        assert serializer_dt == expected_dt
        assert serializer.data["is_extracted_to_db"] == inventory_file.is_extracted_to_db
        assert "file_size" in serializer.data