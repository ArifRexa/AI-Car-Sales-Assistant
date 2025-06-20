from bookings.models import TestDrive
from rest_framework import serializers
from technical_assistance.serializers import CustomerSerializer


class TestDriveSerializer(serializers.ModelSerializer):
    # name = serializers.CharField(source='customer.name')
    customer = CustomerSerializer(read_only=True)
    class Meta:
        model = TestDrive
        fields = ["id", "customer", "start_at", "booking_status", "created_at", "medium"]