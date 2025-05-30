# vehicle_trade_in/tests/test_views.py
import pytest
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from vehicle_trade_in.models import TradeInRequest
from vehicle_trade_in.tests.factories import (
    UserFactory, DealerFactory, CustomerFactory, TradeInRequestFactory
)
from unittest.mock import patch
from django.urls import reverse
from authentication.models import User, Dealer, Customer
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
class TestVehicleTradeInViews(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = UserFactory(user_type="customer")
        self.dealer = DealerFactory()
        self.customer = CustomerFactory(email="customer@example.com")
        self.trade_in = TradeInRequestFactory(dealer=self.dealer, customer=self.customer)

    @disable_signals()
    @patch("vehicle_trade_in.views.run_trade_in_agent")
    def test_chat_api_view_authenticated(self, mock_run_agent):
        mock_run_agent.return_value = "Trade-in request processed"
        self.client.force_authenticate(user=self.user)
        url = reverse("vehicle_trade_in:chat_api")
        data = {
            "message": "I want to trade in my car",
            "email": self.customer.email,
            "dealer_id": self.dealer.id
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["response"] == "Trade-in request processed"
        mock_run_agent.assert_called_once_with(data["message"], self.customer.email, dealer_id=self.dealer.id)

    @disable_signals()
    @patch("vehicle_trade_in.views.run_trade_in_agent")
    def test_chat_api_view_unauthenticated(self, mock_run_agent):
        url = reverse("vehicle_trade_in:chat_api")
        data = {
            "message": "I want to trade in my car",
            "email": self.customer.email,
            "dealer_id": self.dealer.id
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @disable_signals()
    @patch("vehicle_trade_in.views.run_trade_in_agent")
    def test_chat_api_view_invalid_dealer(self, mock_run_agent):
        self.client.force_authenticate(user=self.user)
        url = reverse("vehicle_trade_in:chat_api")
        data = {
            "message": "I want to trade in my car",
            "email": self.customer.email,
            "dealer_id": 999  # Non-existent dealer
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert "error" in response.data
        assert response.data["error"] == "No dealer found with this id"

    @disable_signals()
    @patch("vehicle_trade_in.views.run_trade_in_agent")
    def test_chat_api_view_invalid_data(self, mock_run_agent):
        self.client.force_authenticate(user=self.user)
        url = reverse("vehicle_trade_in:chat_api")
        data = {
            "message": "",
            "email": "invalid_email",
            "dealer_id": -1
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.data
        assert "dealer_id" in response.data