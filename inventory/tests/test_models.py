# inventory/tests/test_models.py
import pytest
from inventory.models import DealerVehicleInventoryFile, VehicleDetails, VehicleItemInventory
from inventory.tests.factories import (
    DealerVehicleInventoryFileFactory, VehicleDetailsFactory, VehicleItemInventoryFactory
)
from authentication.tests.utils import disable_signals
from authentication.models import User, Dealer
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from datetime import date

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
class TestInventoryModels:
    @disable_signals()
    def test_dealer_vehicle_inventory_file_creation(self):
        inventory_file = DealerVehicleInventoryFileFactory()
        assert inventory_file.dealer is not None
        assert inventory_file.file is not None
        assert inventory_file.is_extracted_to_db is False
        assert str(inventory_file) == f"{inventory_file.dealer} - {inventory_file.file.name}"

    @disable_signals()
    def test_vehicle_details_creation(self):
        vehicle = VehicleDetailsFactory()
        assert vehicle.dealer is not None
        assert vehicle.vin.startswith("VIN")
        assert vehicle.stock_id.startswith("STK")
        assert vehicle.plate_no == "ABC123"
        assert vehicle.brand == "Toyota"
        assert vehicle.model == "Camry"
        assert vehicle.year == 2020
        assert vehicle.mileage == 30000
        assert vehicle.body_style == "Sedan"
        assert vehicle.engine_type == "V4"
        assert vehicle.fuel_type == "Gasoline"
        assert vehicle.odometer == "30000"
        assert vehicle.color == "Blue"
        assert vehicle.consign == "No"
        assert vehicle.date_in == date(2023, 1, 1)
        assert vehicle.date_out is None
        assert vehicle.price == Decimal("20000.00")
        assert str(vehicle) == "Toyota - Camry"

    @disable_signals()
    def test_vehicle_details_unique_together(self):
        vehicle1 = VehicleDetailsFactory()
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                VehicleDetailsFactory(dealer=vehicle1.dealer, vin=vehicle1.vin)

    @disable_signals()
    def test_vehicle_item_inventory_creation(self):
        item = VehicleItemInventoryFactory()
        assert item.dealer is not None
        assert item.name == "Engine Oil"
        assert item.code.startswith("ITEM")
        assert item.price == Decimal("50.00")
        assert item.stock_quantity == 100
        assert str(item) == f"Engine Oil - 50.00 - 100"

    @disable_signals()
    def test_vehicle_item_inventory_stock_operations(self):
        item = VehicleItemInventoryFactory(stock_quantity=100)
        item.increase_stock(50)
        assert item.stock_quantity == 150
        item.reduce_stock(30)
        assert item.stock_quantity == 120
        with pytest.raises(ValueError, match="Insufficient stock quantity!"):
            item.reduce_stock(150)