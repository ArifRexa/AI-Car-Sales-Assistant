from rest_framework import serializers
from . import models


class VehicleDetailsSerializer(serializers.ModelSerializer):
    """Serializer for VehicleDetails model"""

    class Meta:
        model = models.VehicleDetails
        fields = "__all__"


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
    email = serializers.EmailField()
    dealer_id = serializers.CharField()
