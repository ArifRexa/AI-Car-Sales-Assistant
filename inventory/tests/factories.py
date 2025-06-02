# inventory/tests/factories.py
import factory
from factory.django import DjangoModelFactory
from authentication.models import User, Dealer
from inventory.models import DealerVehicleInventoryFile, VehicleDetails, VehicleItemInventory
from django.core.files.uploadedfile import SimpleUploadedFile
from decimal import Decimal
from datetime import date

class UserFactory(DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"testuser_{n}@example.com")
    password = factory.PostGenerationMethodCall("set_password", "testpass123")
    name = "Test User"
    user_type = "dealer"
    is_active = True
    phone_number = "+12345678901"
    street_address = "123 Test St"
    zip_code = "12345"
    city = "Test City"
    state = "Test State"
    country = "Test Country"
    lat = 40.7128
    lng = -74.0060
    county = "Test County"

class DealerFactory(DjangoModelFactory):
    class Meta:
        model = Dealer

    user = factory.SubFactory(UserFactory)
    business_name = "Test Dealership"
    registration_source = "organic"

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        """Use get_or_create to avoid duplicate Dealer for the same User."""
        return model_class.objects.get_or_create(
            user=kwargs.pop("user"),
            defaults=kwargs
        )[0]

class DealerVehicleInventoryFileFactory(DjangoModelFactory):
    class Meta:
        model = DealerVehicleInventoryFile

    dealer = factory.SubFactory(DealerFactory)
    file = factory.LazyAttribute(
        lambda _: SimpleUploadedFile("test.xlsx", b"file_content", content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    )
    is_extracted_to_db = False

class VehicleDetailsFactory(DjangoModelFactory):
    class Meta:
        model = VehicleDetails

    dealer = factory.SubFactory(DealerFactory)
    vin = factory.Sequence(lambda n: f"VIN{n:017d}")
    stock_id = factory.Sequence(lambda n: f"STK{n:010d}")
    plate_no = "ABC123"
    brand = "Toyota"
    model = "Camry"
    year = 2020
    mileage = 30000
    body_style = "Sedan"
    engine_type = "V4"
    fuel_type = "Gasoline"
    odometer = "30000"
    color = "Blue"
    consign = "No"
    date_in = date(2023, 1, 1)
    date_out = None
    price = Decimal("20000.00")

class VehicleItemInventoryFactory(DjangoModelFactory):
    class Meta:
        model = VehicleItemInventory

    dealer = factory.SubFactory(DealerFactory)
    name = "Engine Oil"
    code = factory.Sequence(lambda n: f"ITEM{n:010d}")
    price = Decimal("50.00")
    stock_quantity = 100