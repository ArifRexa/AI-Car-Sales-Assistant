from rest_framework import serializers

from authentication.models import Dealer
from voice_assistant.models import CallHistory, CallPurpose


class PhoneNumberInputSerializer(serializers.Serializer):
    """Serializer for taking number from user for outgoing call."""

    phone_number = serializers.CharField()


class TwilioNumberBuySerializer(serializers.ModelSerializer):

    class Meta:
        model = Dealer
        fields = ("twilio_number", "voice")


class TwilioNumberVerifyCodeSendSerializer(serializers.Serializer):
    phone_number = serializers.CharField()


class TwilioNumberCodeVerifySerializer(serializers.Serializer):
    code = serializers.CharField()
    phone_number = serializers.CharField()


class CallHistorySerializer(serializers.ModelSerializer):

    class Meta:
        model = CallHistory
        fields = (
            "id",
            "call_duration",
            "user_name",
            "user_email",
            "call_type",
            "call_status",
            "sender_number",
            "receiver_number",
            "is_user_happy",
        )


class CallPurposeSerializer(serializers.ModelSerializer):
    call = CallHistorySerializer(read_only=True)

    class Meta:
        model = CallPurpose
        fields = "__all__"
