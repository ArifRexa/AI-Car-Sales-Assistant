# vehicle_trade_in/tests/factories.py
import factory
from factory.django import DjangoModelFactory
from authentication.models import User, Dealer, Customer
from inventory.models import VehicleDetails
from vehicle_trade_in.models import TradeInRequest
from decimal import Decimal

class UserFactory(DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"testuser_{n}@example.com")
    password = factory.PostGenerationMethodCall("set_password", "testpass123")
    name = "Test User"
    user_type = "customer"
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
        """Use get_or_create to avoid duplicate Dealer for the same value."""
        return model_class.objects.get_or_create(
            user=kwargs.pop("user"),
            defaults=kwargs
        )[0]

class CustomerFactory(DjangoModelFactory):
    class Meta:
        model = Customer

    email = factory.Sequence(lambda n: f"customer_{n}@example.com")
    name = "Test Customer"
    phone_number = "+12345678901"

class VehicleDetailsFactory(DjangoModelFactory):
    class Meta:
        model = VehicleDetails

    vin = factory.Sequence(lambda n: f"VIN{n:017d}")
    dealer = factory.SubFactory(DealerFactory)
    # Removed model_name, manufacturing_year as they may not exist
    # Add actual fields if known, e.g.:
    # model = "Test Model"
    # year = 2020

class TradeInRequestFactory(DjangoModelFactory):
    class Meta:
        model = TradeInRequest

    dealer = factory.SubFactory(DealerFactory)
    customer = factory.SubFactory(CustomerFactory)
    selected_vehicle = factory.SubFactory(VehicleDetailsFactory)
    model_name = "Old Car"
    manufacturing_date = "2018"
    buying_date = "2019"
    defects = "Minor scratches"
    purchase_price = Decimal("15000.00")
    ai_suggested_trade_in_price = Decimal("12000.00")
    customer_expected_trade_in_price = Decimal("13000.00")