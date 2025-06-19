# technical_assistance/tests/factories.py
import factory
from factory.django import DjangoModelFactory
from authentication.models import User, Dealer, Customer
from technical_assistance.models import TechnicalVisitBooking
from datetime import datetime, timezone

class UserFactory(DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"testuser_{n}@example.com")
    password = factory.PostGenerationMethodCall("set_password", "testpass123")
    name = "Test User"
    user_type = "dealer"
    is_active = True

class DealerFactory(DjangoModelFactory):
    class Meta:
        model = Dealer

    user = factory.SubFactory(UserFactory)
    business_name = "Test Business"
    registration_source = "organic"

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        """Use get_or_create to avoid duplicate Dealer for the same User."""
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

class TechnicalVisitBookingFactory(DjangoModelFactory):
    class Meta:
        model = TechnicalVisitBooking

    dealer = factory.SubFactory(DealerFactory)
    customer = factory.SubFactory(CustomerFactory)
    prefered_time = factory.LazyFunction(lambda: datetime.now(timezone.utc))
    visit_reason = "Equipment malfunction"
    is_visited = False