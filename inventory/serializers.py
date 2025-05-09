from rest_framework import serializers
from . import models


class VehicleDetailsSerializer(serializers.ModelSerializer):
    """Serializer for VehicleDetails model"""

    dealer = serializers.PrimaryKeyRelatedField(read_only=True)
    price = serializers.FloatField()
    mileage = serializers.FloatField()

    class Meta:
        model = models.VehicleDetails
        fields = "__all__"
        # exclude = ["dealer"]


class UserInputSerializer(serializers.Serializer):
    """Serializer for user input"""

    message = serializers.CharField()


class VehicleItemInventorySerializer(serializers.ModelSerializer):
    """Serializer for VehicleItemInventory model"""

    class Meta:
        model = models.VehicleItemInventory
        fields = "__all__"


class DealerVehicleInventoryFileUpload(serializers.Serializer):
    """Serializer for Dealer to upload their own inventory data"""

    inventory_file = serializers.FileField(required=True)


class NewUserInputSerializer(serializers.Serializer):
    """Serializer for user input"""

    message = serializers.CharField()
    email = serializers.CharField()
    dealer_id = serializers.CharField()




class VehicleDetailsDashboardSerializer(serializers.ModelSerializer):
    created_date = serializers.DateTimeField(source='created_at', read_only=True)
    
    class Meta:
        model = models.VehicleDetails
        fields = ['stock_id', 'created_date', 'brand', 'vin', 'model', 'mileage', 'year']