from rest_framework import serializers
from . import models


class PhoneNumberInputSerializer(serializers.Serializer):
    """Serializer for taking number from user for outgoing call."""

    phone_number = serializers.CharField()
