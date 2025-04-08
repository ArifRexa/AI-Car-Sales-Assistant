from rest_framework import serializers
from . import models


class AutomatedNotificationConfigurationUserDetailsSerializers(
    serializers.ModelSerializer
):
    class Meta:
        model = models.User
        fields = [
            "name",
            "email",
            "phone_number",
            "street_address",
            "zip_code",
            "city",
            "country",
        ]


class UserRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.User
        fields = ["name", "email", "password"]
        extra_kwargs = {
            "password": {"write_only": True, "required": True},
        }

    def validate_password(self, password):
        if len(password) < 8:
            raise serializers.ValidationError(
                "Password must be at least 8 characters long."
            )
        return password

    def create(self, validate_data):
        print("Validate Data", validate_data)
        user = models.User.objects.create_user(**validate_data)
        return user


class UserGoogleLoginSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
