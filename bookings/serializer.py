from rest_framework import serializers

from bookings.models import TestDrive



class TestDriveSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='customer.name')
    class Meta:
        model = TestDrive
        fields = ["id", "name", "start_at"]