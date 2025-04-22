# admin_dashboard/serializers.py
from rest_framework import serializers


class TotalDealersCountSerializer(serializers.Serializer):
    """
    Serializer for the response of the total dealers count API.
    """
    status = serializers.CharField(max_length=20)
    message = serializers.CharField(max_length=255)
    dealer_count = serializers.IntegerField()


class LastMonthDealersCountSerializer(serializers.Serializer):
    """
    Serializer for the response of the last month's dealer count API.
    """
    status = serializers.CharField(max_length=20)
    message = serializers.CharField(max_length=255)
    dealer_count = serializers.IntegerField()
    period = serializers.DictField(
        child=serializers.CharField(max_length=10),
        help_text="Date range of the last month (start and end dates)"
    )


class AIPickedCallDurationSerializer(serializers.Serializer):
    """
    Serializer for the total call duration of AI-picked calls.
    """
    status = serializers.CharField(max_length=20)
    message = serializers.CharField(max_length=255)
    total_duration = serializers.DecimalField(max_digits=12, decimal_places=2)
    call_count = serializers.IntegerField()
