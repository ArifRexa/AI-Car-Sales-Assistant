from rest_framework import serializers

from authentication.models import Dealer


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
