# bookings/tests/factories.py
import factory
from factory.django import DjangoModelFactory
from authentication.models import User, Customer, Dealer
from inventory.models import VehicleDetails
from bookings.models import TestDrive
from datetime import datetime, timezone

class UserFactory(DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"testuser_{n}@example.com")
    password = factory.PostGenerationMethodCall("set_password", "testpass123")
    name = "Test User"
    user_type = "dealer"  # Only used for dealer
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

class CustomerFactory(DjangoModelFactory):
    class Meta:
        model = Customer

    email = factory.Sequence(lambda n: f"customer_{n}@example.com")

class DealerFactory(DjangoModelFactory):
    class Meta:
        model = Dealer

    user = factory.SubFactory(UserFactory)
    business_name = "Test Dealership"
    registration_source = "organic"

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        return model_class.objects.get_or_create(
            user=kwargs.pop("user"),
            defaults=kwargs
        )[0]

class VehicleDetailsFactory(DjangoModelFactory):
    class Meta:
        model = VehicleDetails

    dealer = factory.SubFactory(DealerFactory)
    vin = factory.Sequence(lambda n: f"VIN{n:017d}")
    stock_id = factory.Sequence(lambda n: f"STK{n:010d}")
    brand = "Toyota"
    model = "Camry"
    year = 2020
    mileage = 30000
    price = 20000.00

class TestDriveFactory(DjangoModelFactory):
    class Meta:
        model = TestDrive

    calendar_event_name = factory.Sequence(lambda n: f"Test Drive {n}")
    customer = factory.SubFactory(CustomerFactory)
    dealer = factory.SubFactory(DealerFactory)
    vehicle = factory.SubFactory(VehicleDetailsFactory)
    start_at = factory.LazyFunction(lambda: datetime(2025, 6, 4, 10, 0, tzinfo=timezone.utc))
    end_at = factory.LazyFunction(lambda: datetime(2025, 6, 4, 11, 0, tzinfo=timezone.utc))
    booking_status = "approved"
    is_calender_event_created = False