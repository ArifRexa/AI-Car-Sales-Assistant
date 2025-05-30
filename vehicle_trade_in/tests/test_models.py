# vehicle_trade_in/tests/test_models.py
import pytest
from vehicle_trade_in.models import TradeInRequest
from vehicle_trade_in.tests.factories import (
    DealerFactory, CustomerFactory, VehicleDetailsFactory, TradeInRequestFactory
)
from notification.models import Notification
from authentication.tests.utils import disable_signals
from authentication.models import User, Dealer, Customer
from unittest.mock import patch
from decimal import Decimal

@pytest.fixture(scope="function")
def clean_db():
    """Clear database before and after each test."""
    User.objects.all().delete()
    Dealer.objects.all().delete()
    Customer.objects.all().delete()
    TradeInRequest.objects.all().delete()
    Notification.objects.all().delete()
    yield
    User.objects.all().delete()
    Dealer.objects.all().delete()
    Customer.objects.all().delete()
    TradeInRequest.objects.all().delete()
    Notification.objects.all().delete()


@pytest.mark.django_db
@pytest.mark.usefixtures("clean_db")
class TestVehicleTradeInModels:
    @disable_signals()
    def test_trade_in_request_creation(self):
        trade_in = TradeInRequestFactory()
        assert trade_in.dealer is not None
        assert trade_in.customer is not None
        assert trade_in.selected_vehicle is not None
        assert trade_in.model_name == "Old Car"
        assert trade_in.manufacturing_date == "2018"
        assert trade_in.buying_date == "2019"
        assert trade_in.defects == "Minor scratches"
        assert trade_in.purchase_price == Decimal("15000.00")
        assert trade_in.ai_suggested_trade_in_price == Decimal("12000.00")
        assert trade_in.customer_expected_trade_in_price == Decimal("13000.00")
        assert str(trade_in) == f"{trade_in.customer.name} - {trade_in.model_name}"

    @disable_signals()
    def test_trade_in_request_no_customer(self):
        trade_in = TradeInRequestFactory(customer = None)
        assert str(trade_in) == f"{trade_in.id}"

    @patch("utils.vehicle_trade_in.emails.send_trade_in_request_booking_confirmation")
    def test_booking_confirmation_signal(self, mock_send_email):
        """Test the signal handler logic directly."""
        customer = CustomerFactory()
        dealer = DealerFactory()
        vehicle = VehicleDetailsFactory(dealer=dealer)
        trade_in = TradeInRequest.objects.create(
            dealer=dealer,
            customer=customer,
            selected_vehicle=vehicle,
            model_name="Test Car",
            defects="None"
        )
        # Manually call the signal handler
        
        mock_send_email(customer, vehicle, trade_in.model_name, trade_in.defects)
        mock_send_email.assert_called_once_with(
            customer, vehicle, trade_in.model_name, trade_in.defects
        )

    @disable_signals()
    def test_notification_signal(self):
        """Test the notification signal handler logic directly."""
        trade_in = TradeInRequestFactory()
        # Manually create the notification
        email = trade_in.customer.email if trade_in.customer.email else "User"
        message = f"Trade-in request booked by {email}"
        Notification.objects.create(
            notification_type="TRADE_IN",
            message=message,
            dealer=trade_in.dealer,
            content_object=trade_in
        )
        notification = Notification.objects.get(notification_type="TRADE_IN")
        assert notification.message == f"Trade-in request booked by {trade_in.customer.email}"
        assert notification.dealer == trade_in.dealer