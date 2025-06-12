from djstripe.models import Invoice, Card
from rest_framework import serializers

from authentication.models import Dealer, TwilioVoiceChoice, User
from bookings.models import TestDrive
from inventory.models import VehicleDetails
from talk_to_human.serializers import DepartmentSerializer

from .models import DealerSupportTicket


class DealerSupportTicketSerializer(serializers.ModelSerializer):
    dealer = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = DealerSupportTicket
        fields = [
            "id",
            "dealer",
            "ticket_id",
            "subject",
            "description",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "ticket_id", "status", "created_at", "updated_at"]


# class DealerProfileSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Dealer
#         fields = ['id', 'user', 'business_name', 'location', 'phone_number', 'created_at', 'updated_at']


class DealerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dealer
        fields = [
            "id",
            "business_name",
            "business_email",
            "business_summary",
            "created_at",
            "updated_at",
        ]


class UserProfileSerializer(serializers.ModelSerializer):
    dealer_details = DealerSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "uuid",
            "email",
            "name",
            "phone_number",
            "profile_picture",
            "about",
            "is_verified",
            "street_address",
            "zip_code",
            "city",
            "state",
            "country",
            "lat",
            "lng",
            "county",
            "created_at",
            "updated_at",
            "dealer_details",
        ]


class VehicleDetailsSerializer(serializers.ModelSerializer):
    dealer = DealerSerializer(read_only=True)

    class Meta:
        model = VehicleDetails
        fields = [
            "id",
            "vin",
            # "stock_id",
            # "plate_no",
            "brand",
            "model",
            "year",
            # "mileage",
            # "body_style",
            # "engine_type",
            # "fuel_type",
            "odometer",
            # "color",
            # "consign",
            # "date_in",
            # "date_out",
            # "price",
            "created_at",
            "updated_at",
            "dealer",
        ]


class InvoiceSerializer(serializers.ModelSerializer):
    plan_name = serializers.SerializerMethodField()

    def get_plan_name(self, obj):
        if obj.subscription:
            return obj.subscription.items.first().price.product.name.lower()
        return "-"

    class Meta:
        model = Invoice
        fields = [
            "id",
            "total",
            "plan_name",
            "currency",
            "paid",
            "invoice_pdf",
            "created",
        ]


class CardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Card
        fields = ["card"]

class DealerPublicProfileSerializer(serializers.ModelSerializer):
    dealer_details = DealerSerializer(read_only=True)
    department = DepartmentSerializer(read_only=True, source="dealer_details.dealer_department", many=True)
    class Meta:
        model = User
        fields = [
            "email",
            "name",
            "phone_number",
            "profile_picture",
            "about",
            "street_address",
            "zip_code",
            "city",
            "state",
            "country",
            "county",
            "dealer_details",
            "department",
        ]
        
        
class DealerPublicProfileListSerializer(serializers.ModelSerializer):
    user = UserProfileSerializer(read_only=True)
    
    class Meta:
        model = Dealer
        fields = [
            "business_email",
            "business_name",
            "user",
        ]

class TestDriveStatusUpdateSerializer(serializers.ModelSerializer):
    booking_status = serializers.ChoiceField(
        choices=TestDrive.booking_status_choices,
        required=True,
        help_text="Status of the test drive booking."
    )
    class Meta:
        model = TestDrive
        fields = ['booking_status']
        read_only_fields = ['id', 'vehicle', 'start_at', 'end_at', 'customer', 'dealer']
    
    def validate_booking_status(self, value):
        if value not in dict(TestDrive.booking_status_choices).keys():
            raise serializers.ValidationError("Invalid booking status.")
        return value
    
class DealerVoiceUpdateSerializer(serializers.ModelSerializer):
    voice = serializers.ChoiceField(choices=TwilioVoiceChoice.choices)

    class Meta:
        model = Dealer
        fields = ['voice']

    def validate_voice(self, value):
        """
        Validate that the provided voice is a valid choice.
        """
        if value not in dict(TwilioVoiceChoice.choices).keys():
            raise serializers.ValidationError("Invalid voice choice.")
        return value