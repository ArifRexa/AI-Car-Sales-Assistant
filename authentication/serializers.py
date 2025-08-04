from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from . import models


class UserDeatilsSerializer(serializers.ModelSerializer):
    profile_picture = serializers.SerializerMethodField()

    def get_profile_picture(self, obj):
        if obj.profile_picture:
            request = self.context.get("request")
            if request is not None:
                return request.build_absolute_uri(obj.profile_picture.url)
            return (
                obj.profile_picture.url
            )  # Fallback to relative URL if request is not available
        return None

    class Meta:
        model = models.User
        exclude = ["password", "is_admin", "is_staff", "is_superuser"]


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    # profile_picture = serializers.CharField(
    #     required=False,
    #     allow_null=True,
    # )
    class Meta:
        model = models.User
        fields = [
            "name",
            "phone_number",
            "website",
            "profile_picture",
            "cover_photo",
            "is_remembered",
            "street_address",
            "city",
            "state",
            "country",
            "zip_code",
            "about",
        ]


class DealerBusinessInformationUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Dealer
        fields = ["business_name", "business_email", "business_summary"]


class DealerInformationSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()

    def get_image(self, obj):
        if obj.user.profile_picture:
            request = self.context.get("request")
            if request is not None:
                return request.build_absolute_uri(obj.user.profile_picture.url)
            return (
                obj.user.profile_picture.url
            )  # Fallback to relative URL if request is not available
        return None

    class Meta:
        model = models.Dealer
        fields = ["business_name", "created_at", "image"]


# class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
#     def validate(self, attrs):
#         data = super().validate(attrs)

#         if not self.user.is_verified:
#             raise serializers.ValidationError("Please verify your email address.")

#         # Add the full user object
#         user_data = UserDeatilsSerializer(self.user).data
#         data["user"] = user_data


#         return data

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    is_remembered = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        # Debug: Print request data to verify input
        print("Request attrs:", attrs)

        # Extract is_remembered from the input data
        is_remembered = attrs.get('is_remembered', False)

        # Validate credentials and get token data
        data = super().validate(attrs)

        # Check if user is verified
        if not self.user.is_verified:
            raise serializers.ValidationError("Please verify your email address.")
        
        print("User is_remembered before save:", is_remembered)
        
        if not is_remembered:
            # If is_remembered is False, set it to False in the user model
            is_remembered = False

        # Save is_remembered to the user model
        self.user.is_remembered = is_remembered
        self.user.save()
        self.user.refresh_from_db()  # Ensure the latest data is loaded

        # Debug: Verify the saved value
        print("User is_remembered after save:", self.user.is_remembered)

        # Add user details to the response
        user_serializer = UserDeatilsSerializer(
            self.user,
            context=self.context,
        )
        data["user"] = user_serializer.data

        # Add is_remembered to the response
        data["is_remembered"] = is_remembered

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
        user = models.User.objects.create_user(**validate_data)
        return user


class DealerRegistrationSerializer(serializers.ModelSerializer):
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

    def create(self, validated_data):
        user = models.User.objects.create_dealer(**validated_data)
        return user


class ResendEmailVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)

    def validate_email(self, value):
        try:
            user = models.User.objects.get(email=value)
            if user.is_verified:
                raise serializers.ValidationError("Email is already verified.")
            return value
        except models.User.DoesNotExist:
            raise serializers.ValidationError("User with this email does not exist.")

    def resend_verification_email(self):
        """Resend the email verification link to the user."""
        user = models.User.objects.get(email=self.validated_data["email"])
        if user.can_resend_verification_email():
            user.increment_resend_count()
            # Logic to send email goes here
            return True
        return False


class UserGoogleLoginSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)


User = get_user_model()


class EmailVerificationSerializer(serializers.Serializer):
    uid = serializers.CharField(required=True)
    token = serializers.CharField(required=True)

    # def save(self):
    #     email = self.validated_data["email"]
    #     user = get_object_or_404(User, email=email)
    #     print("*"*100)
    #     print("User found:", user)
    #     user.is_verified = True
    #     user.is_active = True
    #     user.save()
    #     return user


class ResetPasswordRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)


class PasswordResetSerializer(serializers.Serializer):
    uid = serializers.CharField(required=True)
    token = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)

    def validate_new_password(self, value):
        if len(value) < 8:
            raise serializers.ValidationError(
                "Password must be at least 8 characters long."
            )
        return value


class DealerListSerializer(serializers.ModelSerializer):
    user = UserDeatilsSerializer()

    class Meta:
        model = models.Dealer
        fields = ["id", "business_name", "business_email", "user"]


class DealerNotificationSettingsConfigureSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Dealer
        exclude = [
            "stripe_customer",
            "business_name",
            "business_email",
            "business_summary",
            "user",
        ]


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(
        required=True, write_only=True, style={"input_type": "password"}
    )
    new_password = serializers.CharField(
        required=True, write_only=True, style={"input_type": "password"}
    )

    def validate_new_password(self, new_password):
        if len(new_password) < 8:
            raise serializers.ValidationError(
                "New Password must be at least 8 characters long."
            )
        return new_password
        return new_password
