from rest_framework import serializers
from . import models
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer


class UserDeatilsSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.User
        exclude = ["password", "is_admin", "is_staff", "is_superuser"]


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)

        # Add the full user object
        user_data = UserDeatilsSerializer(self.user).data
        data["user"] = user_data

        return data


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
        fields = ["name", "email", "password", "user_type"]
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
        user_type = validate_data.get("user_type")

        if user_type == "admin":
            user = models.User.objects.create_superuser(**validate_data)

        elif user_type == "dealer":
            user = models.User.objects.create_dealer(**validate_data)

        else:
            user = models.User.objects.create_user(**validate_data)
        return user


class UserGoogleLoginSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
