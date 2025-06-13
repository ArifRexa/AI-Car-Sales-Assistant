from rest_framework import serializers
from . import models


class VehicleDetailsSerializer(serializers.ModelSerializer):
    """Serializer for VehicleDetails model"""

    dealer = serializers.PrimaryKeyRelatedField(read_only=True)
    # price = serializers.FloatField(required=False)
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
            # "stock_id",
            "created_date",
            "brand",
            "vin",
            "model",
            # "mileage",
            "year",
        ]


class DealerVehicleInventoryFileSerializer(serializers.ModelSerializer):
    file_name = serializers.SerializerMethodField()
    created_date = serializers.DateTimeField(source="created_at", read_only=True)
    file_size = serializers.SerializerMethodField()

    class Meta:
        model = models.DealerVehicleInventoryFile
        fields = ["id", "file", "file_name", "created_date", "is_extracted_to_db", "file_size"]

    def get_file_name(self, obj):
        return obj.file.name.split("/")[-1]


    # def get_file_size(self, obj):
    #     try:
    #         return obj.file.size  # Fetches size instantly from storage
    #     except (AttributeError, ValueError, FileNotFoundError):
    #         return None  # Handle cases where file is missing or inaccessible
        
    def get_file_size(self, obj):
        try:
            size = obj.file.size  # Size in bytes
            for unit in ['B', 'KB', 'MB', 'GB']:
                if size < 1000:  # Use 1000 for decimal-based units
                    return f"{size:.2f} {unit}"
                size /= 1000
            return f"{size:.2f} TB"
        except (AttributeError, ValueError, FileNotFoundError):
            return None  # Handle cases where file is missing or inaccessible
