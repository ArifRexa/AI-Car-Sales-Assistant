from allauth.socialaccount.models import SocialAccount
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from google.auth.transport.requests import Request
from google.oauth2 import id_token
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.generics import ListAPIView
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from user_agents import parse
from rest_framework.throttling import UserRateThrottle, AnonRateThrottle

from admin_dashboard.models import ChatHistory
from authentication.permissions import IsDealer
from utils.authentication.emails import (
    send_registration_email_verification_mail,
    send_reset_password_confirmation,
    send_reset_password_link,
)
from utils.helper_functions import verify_onetime_user_token

from . import models, serializers
from .tasks import (  # Import the Celery task
    send_login_alert_email_task,
    send_registration_email_verification_task,
)


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = serializers.CustomTokenObtainPairSerializer
    throttle_classes = [UserRateThrottle, AnonRateThrottle]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.user

        if hasattr(user, "dealer_details"):
            if user.dealer_details.sign_in_notification_method != "dont_send":
                try:
                    ip = None
                    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
                    if x_forwarded_for:
                        ip = x_forwarded_for.split(",")[0]
                    else:
                        ip = request.META.get("REMOTE_ADDR")

                    device = parse(request.META.get("HTTP_USER_AGENT", ""))

                    # send_login_alert_email(user, device, ip)
                    send_login_alert_email_task.delay(user.id, str(device), ip)

                except Exception as e:
                    print(str(e))

        return Response(serializer.validated_data, status=status.HTTP_200_OK)


# class UserRegistrationView(APIView):
#     """User Registration"""

#     @swagger_auto_schema(
#         tags=["Authentication"], request_body=serializers.UserRegistrationSerializer
#     )
#     def post(self, request, *args, **kwargs):
#         data = request.data
#         serializer = serializers.UserRegistrationSerializer(data=data)
#         if serializer.is_valid():
#             user = serializer.save()
#             try:
#                 # Send link for email verification
#                 send_registration_email_verification_mail(user)
#                 return Response(
#                     {"detail": "Registration successful. Please verify your email."},
#                     status=status.HTTP_201_CREATED,
#                 )
#             except Exception as e:
#                 # Handle email sending failure
#                 return Response(
#                     {
#                         "detail": f"Registration successful, but failed to send verification email: {str(e)}"
#                     },
#                     status=status.HTTP_500_INTERNAL_SERVER_ERROR,
#                 )
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class DealerRegistrationView(APIView):
    permission_classes = [AllowAny]  # No authentication required

    @swagger_auto_schema(
        tags=["Authentication"],
        request_body=serializers.DealerRegistrationSerializer,
        responses={
            201: openapi.Response(
                description="Registration successful. Please verify your email."
            ),
            400: "Invalid input",
            500: "Server error",
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = serializers.DealerRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            try:
                user = serializer.save()  # Creates User via create_dealer
                registration_source = "organic"
                session_id = request.query_params.get("session_id")

                # Handle source=ai and chat history transfer
                if request.query_params.get("source") == "ai":
                    registration_source = "by_ai"
                    if session_id:
                        ChatHistory.objects.filter(
                            session_id=session_id, user__isnull=True
                        ).update(user=user)

                # Check if Dealer already exists, update or create
                dealer, created = models.Dealer.objects.get_or_create(
                    user=user, defaults={"registration_source": registration_source}
                )
                if not created:
                    # Update existing Dealer if needed
                    dealer.registration_source = registration_source
                    dealer.save()

                # Send email verification
                try:
                    # send_registration_email_verification_mail(user)
                    send_registration_email_verification_task.delay(user.id)
                    return Response(
                        {
                            "detail": "Registration successful. Please verify your email."
                        },
                        status=status.HTTP_201_CREATED,
                    )
                except Exception as e:
                    return Response(
                        {
                            "detail": f"Registration successful, but failed to send verification email: {str(e)}"
                        },
                        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    )
            except Exception as e:
                return Response(
                    {"detail": f"Registration failed: {str(e)}"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# class RegistrationEmailVerificationView(APIView):
#     @swagger_auto_schema(
#         tags=["Authentication"], request_body=serializers.EmailVerificationSerializer
#     )
#     def post(self, request, *args, **kwargs):
#         serializer = serializers.EmailVerificationSerializer(data=request.data)
#         if serializer.is_valid():
#             uid = serializer.validated_data["uid"]
#             token = serializer.validated_data["token"]
#             user = verify_onetime_user_token(uid, token)
#             if user:
#                 if user.is_verified:
#                     return Response(
#                         {"detail": "Email already verified"}, status=status.HTTP_200_OK
#                     )
#                 user.is_verified = True
#                 user.save()

#                 return Response(
#                     {"detail": "Email verification successful"},
#                     status=status.HTTP_200_OK,
#                 )
#             return Response(
#                 {"detail": "Invalid or expired Link"},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RegistrationEmailVerificationView(APIView):
    @swagger_auto_schema(
        tags=["Authentication"], request_body=serializers.EmailVerificationSerializer
    )
    def post(self, request, *args, **kwargs):
        serializer = serializers.EmailVerificationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        uid = serializer.validated_data["uid"]
        token = serializer.validated_data["token"]

        user = verify_onetime_user_token(uid, token)
        if not user:
            return Response(
                {"detail": "Invalid or expired link"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user.is_verified:
            return Response(
                {"detail": "Email already verified"}, status=status.HTTP_200_OK
            )

        try:
            with transaction.atomic():
                user.is_verified = True
                user.save()
            return Response(
                {"detail": "Email verification successful"},
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            return Response(
                {"detail": f"Server error: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class ResetPasswordView(ViewSet):
    # Forgot password request
    @swagger_auto_schema(
        tags=["Authentication"], request_body=serializers.ResetPasswordRequestSerializer
    )
    @action(detail=False, methods=["post"], url_path="request-reset-password")
    def request_reset_password_link(self, request):
        serializer = serializers.ResetPasswordRequestSerializer(data=request.data)
        if serializer.is_valid():
            try:
                email = serializer.validated_data["email"]
                user = models.User.objects.get(email=email)

            except models.User.DoesNotExist:
                return Response(
                    {"detail": "User not found with this email"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            send_reset_password_link(user)
            return Response(
                {"detail": "Password reset link sent to your email address"}
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        tags=["Authentication"], request_body=serializers.PasswordResetSerializer
    )
    @action(detail=False, methods=["post"], url_path="reset-password")
    def reset_password(self, request):
        serializer = serializers.PasswordResetSerializer(data=request.data)

        if serializer.is_valid():
            uid = serializer.validated_data["uid"]
            token = serializer.validated_data["token"]
            new_password = serializer.validated_data["new_password"]

            user = verify_onetime_user_token(uid, token)

            if user:
                if not user.is_verified:
                    return Response({"detail": "Please Verify you email first."})
                user.set_password(new_password)
                user.save()

                # Send confirmation email
                user_agent = request.META.get("HTTP_USER_AGENT", "")
                send_reset_password_confirmation(user=user, user_agent=user_agent)

                return Response(
                    {"detail": "Your password has been successfully changed."},
                    status=status.HTTP_200_OK,
                )
            return Response(
                {"detail": "Invalid or expired link"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserProfileUpdateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    @swagger_auto_schema(
        tags=["Authentication"], request_body=serializers.UserProfileUpdateSerializer
    )
    def patch(self, request, *args, **kwargs):
        user = request.user
        serializer = serializers.UserProfileUpdateSerializer(
            user, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "detail": "User profile updated successfully.",
                    "data": serializer.data
                },
                status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class DealerBusinessProfileInformationUpdateView(APIView):
    permission_classes = [IsDealer]

    @swagger_auto_schema(
        tags=["Authentication"],
        request_body=serializers.DealerBusinessInformationUpdateSerializer,
    )
    def patch(self, request, *args, **kwargs):
        try:
            dealer = request.user.dealer_details
        except models.Dealer.DoesNotExist:
            return Response(
                {"detail": "Dealer profile not found."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = serializers.DealerBusinessInformationUpdateSerializer(
            dealer, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response(
                {"detail": "Dealer business profile updated successfully."},
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserGoogleLoginView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        tags=["Authentication"], request_body=serializers.UserGoogleLoginSerializer
    )
    def post(self, request, *args, **kwargs):
        # Get the token from the request body
        token = request.data.get("token")

        if not token:
            return Response(
                {"detail": "Token is required"}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Validate the Google ID token
            client_id = settings.GOOGLE_CLIENT_ID
            user_info = id_token.verify_oauth2_token(token, Request(), client_id)

            # Extract user info from the validated token
            email = user_info.get("email")
            user_id = user_info.get("sub")
            name = user_info.get("name", email)

            if not email:
                return Response(
                    {"detail": "Email not found in token"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Get or create the Django user first
            User = get_user_model()
            existing_user = User.objects.filter(email=email).first()

            if not existing_user:
                # Create a new user if none exists
                existing_user = User.objects.create_dealer(
                    email=email,
                    name=name,
                )

            # Create or get the SocialAccount
            social_account, created = SocialAccount.objects.get_or_create(
                provider="google",
                uid=user_id,
                defaults={
                    "user": existing_user,
                    "extra_data": user_info,
                },
            )

            # Ensure the social account is linked to the user
            if social_account.user != existing_user:
                social_account.user = existing_user
                social_account.save()

            # Manually create a SocialLogin object
            # social_login = SocialLogin(account=social_account, user=existing_user)

            # Generate JWT token for the authenticated user
            refresh = RefreshToken.for_user(existing_user)

            return Response(
                {
                    "access_token": str(refresh.access_token),
                    "refresh_token": str(refresh),
                    "user": serializers.UserDeatilsSerializer(existing_user).data,
                },
                status=status.HTTP_200_OK,
            )

        except ValueError as e:
            print(str(e))
            return Response(
                {"detail": "Invalid token"}, status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            print(str(e))
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ResendEmailVerificationView(APIView):
    permission_classes = [AllowAny]
    serializer_class = serializers.ResendEmailVerificationSerializer

    @swagger_auto_schema(
        tags=["Authentication"],
        request_body=serializers.ResendEmailVerificationSerializer,
        responses={
            200: openapi.Response(
                description="Verification email resent successfully."
            ),
            400: openapi.Response(
                description="Invalid input or resend limit reached.",
                examples={
                    "application/json": {
                        "detail": "You have reached the maximum resend attempts."
                    }
                },
            ),
            500: openapi.Response(
                description="Server error",
                examples={
                    "application/json": {"detail": "Failed to send verification email."}
                },
            ),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = serializers.ResendEmailVerificationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data["email"]
        user = models.User.objects.get(email=email)

        # Check if user can resend
        can_resend, message = user.can_resend_verification_email()
        if not can_resend:
            return Response({"detail": message}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Send verification email
            send_registration_email_verification_mail(user)
            # Increment resend count
            user.increment_resend_count()
            return Response(
                {"detail": "Verification email resent successfully."},
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            return Response(
                {"detail": f"Failed to send verification email: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# class DealerListAPIView(ListAPIView):
#     serializer_class = serializers.DealerListSerializer
#     queryset = models.Dealer.objects.prefetch_related("user")
#     filter_backends = [SearchFilter, OrderingFilter]
#     search_fields = ["user__name", "business_name"]
class DealerListAPIView(ListAPIView):
    permission_classes = [IsAuthenticated]  # Add this
    serializer_class = serializers.DealerListSerializer
    queryset = models.Dealer.objects.prefetch_related("user")
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["user__name", "business_name"]


class DealerNotificationSettingsConfiguration(APIView):
    permission_classes = [IsDealer]

    @swagger_auto_schema(
        tags=["Authentication"],
        operation_summary="Retrieve dealer notification settings",
        operation_description="Retrieve the notification settings for the authenticated dealer.",
        responses={
            200: serializers.DealerNotificationSettingsConfigureSerializer,
            401: openapi.Response(
                description="Unauthorized",
                examples={
                    "application/json": {
                        "detail": "Authentication credentials were not provided."
                    }
                },
            ),
            403: openapi.Response(
                description="Forbidden",
                examples={
                    "application/json": {
                        "detail": "You do not have permission to perform this action."
                    }
                },
            ),
        },
        security=[{"Bearer": []}],
    )
    def get(self, request, *args, **kwargs):
        dealer = request.user.dealer_details
        serializer = serializers.DealerNotificationSettingsConfigureSerializer(dealer)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        tags=["Authentication"],
        request_body=serializers.DealerNotificationSettingsConfigureSerializer,
    )
    def patch(self, request, *args, **kwargs):
        dealer = request.user.dealer_details

        serializer = serializers.DealerNotificationSettingsConfigureSerializer(
            dealer, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response(
                {"detail": "Notification settings updated successfully."},
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]  # Add this

    @swagger_auto_schema(
        tags=["Authentication"],
        request_body=serializers.PasswordChangeSerializer,
    )
    def post(self, request, *args, **kwargs):
        serializer = serializers.PasswordChangeSerializer(data=request.data)
        user = request.user

        if serializer.is_valid():
            old_password = serializer.validated_data["old_password"]
            new_password = serializer.validated_data["new_password"]

            if not user.check_password(old_password):
                return Response(
                    {"detail": "Incorrect old password."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user.set_password(new_password)
            user.save()

            return Response(
                {"detail": "Password change successfully."}, status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
