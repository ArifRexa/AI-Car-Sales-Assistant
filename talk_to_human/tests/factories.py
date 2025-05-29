# talk_to_human/tests/factories.py
import factory
from factory.django import DjangoModelFactory
from authentication.models import User, Dealer, Customer
from talk_to_human.models import Department, DepartmentEmployee, TalkToHumanBookings
from datetime import datetime, timezone

class UserFactory(DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"testuser_{n}@example.com")
    password = factory.PostGenerationMethodCall("set_password", "testpass123")
    name = "Test User"
    user_type = "dealer"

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

class DepartmentFactory(DjangoModelFactory):
    class Meta:
        model = Department

    dealer = factory.SubFactory(DealerFactory)
    department_name = "Sales"
    department_email = factory.Sequence(lambda n: f"sales_{n}@example.com")

class DepartmentEmployeeFactory(DjangoModelFactory):
    class Meta:
        model = DepartmentEmployee

    department = factory.SubFactory(DepartmentFactory)
    name = "John Doe"
    routing_type = "MOBILE"
    phone_number = "+12345678901"

class TalkToHumanBookingsFactory(DjangoModelFactory):
    class Meta:
        model = TalkToHumanBookings

    dealer = factory.SubFactory(DealerFactory)
    customer = factory.SubFactory(CustomerFactory)
    preferred_date_time = factory.LazyFunction(lambda: datetime.now(timezone.utc))
    department = factory.SubFactory(DepartmentFactory)
    is_talked = False