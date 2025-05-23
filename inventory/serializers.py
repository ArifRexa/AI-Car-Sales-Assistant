from rest_framework import serializers
from . import models


class VehicleDetailsSerializer(serializers.ModelSerializer):
    """Serializer for VehicleDetails model"""

    dealer = serializers.PrimaryKeyRelatedField(read_only=True)
    price = serializers.FloatField(required=False)
    mileage = serializers.FloatField(required=False)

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
    created_date = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = models.VehicleDetails
        fields = [
            "stock_id",
            "created_date",
            "brand",
            "vin",
            "model",
            "mileage",
            "year",
        ]


class DealerVehicleInventoryFileSerializer(serializers.ModelSerializer):
    file_name = serializers.SerializerMethodField()
    created_date = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = models.DealerVehicleInventoryFile
        fields = ["id", "file", "file_name", "created_date", "is_extracted_to_db"]

    def get_file_name(self, obj):
        return obj.file.name.split("/")[-1]
