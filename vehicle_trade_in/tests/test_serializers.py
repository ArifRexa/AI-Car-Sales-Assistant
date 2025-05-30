# vehicle_trade_in/tests/test_serializers.py
import pytest
from vehicle_trade_in.serializers import (
    UserSerializer, TradeInChatRequestSerializer, TradeInChatResponseSerializer,
    TradeInRequestSerializer
)
from vehicle_trade_in.tests.factories import TradeInRequestFactory, UserFactory, CustomerFactory
from authentication.models import User, Dealer, Customer
from vehicle_trade_in.models import TradeInRequest
from authentication.tests.utils import disable_signals

@pytest.fixture(scope="function")
def clean_db():
    """Clear database before and after each test."""
    User.objects.all().delete()
    Dealer.objects.all().delete()
    Customer.objects.all().delete()
    TradeInRequest.objects.all().delete()
    yield
    User.objects.all().delete()
    Dealer.objects.all().delete()
    Customer.objects.all().delete()
    TradeInRequest.objects.all().delete()

@pytest.mark.django_db
@pytest.mark.usefixtures("clean_db")
class TestVehicleTradeInSerializers:
    @disable_signals()
    def test_user_serializer(self):
        user = UserFactory()
        serializer = UserSerializer(user)
        assert serializer.data["email"] == user.email
        assert serializer.data["name"] == user.name
        assert serializer.data["phone_number"] == user.phone_number
        assert serializer.data["street_address"] == user.street_address
        assert serializer.data["zip_code"] == user.zip_code
        assert serializer.data["city"] == user.city
        assert serializer.data["state"] == user.state
        assert serializer.data["country"] == user.country
        assert serializer.data["lat"] == str(user.lat)  # Expect string
        assert serializer.data["lng"] == str(user.lng)  # Expect string
        assert serializer.data["county"] == user.county

    @disable_signals()
    def test_trade_in_chat_request_serializer_valid(self):
        data = {
            "message": "I want to trade in my car",
            "email": "customer@example.com",
            "dealer_id": 1
        }
        serializer = TradeInChatRequestSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.validated_data == data

    @disable_signals()
    def test_trade_in_chat_request_serializer_invalid(self):
        data = {
            "message": "I want to trade in my car",
            "email": "invalid_email",
            "dealer_id": -1
        }
        serializer = TradeInChatRequestSerializer(data=data)
        assert not serializer.is_valid()
        assert "email" in serializer.errors
        assert "dealer_id" in serializer.errors

    @disable_signals()
    def test_trade_in_chat_response_serializer(self):
        data = {"response": "Trade-in request processed"}
        serializer = TradeInChatResponseSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.data == data
