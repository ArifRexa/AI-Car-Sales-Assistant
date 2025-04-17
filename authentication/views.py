from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from . import serializers
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import AllowAny
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from rest_framework import status
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from allauth.socialaccount.models import SocialAccount, SocialToken, SocialLogin
from allauth.socialaccount.helpers import complete_social_login
from allauth.socialaccount import app_settings
import requests
from google.oauth2 import id_token
from google.auth.transport.requests import Request
from django.conf import settings
from rest_framework_simplejwt.views import TokenObtainPairView


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = serializers.CustomTokenObtainPairSerializer


class UserRegistrationView(APIView):
    """User Registration"""

    @swagger_auto_schema(
        tags=["Authentication"], request_body=serializers.UserRegistrationSerializer
    )
    def post(self, request, *args, **kwargs):
        serializer = serializers.UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)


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
                {"error": "Token is required"}, status=status.HTTP_400_BAD_REQUEST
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
                    {"error": "Email not found in token"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Get or create the Django user first
            User = get_user_model()
            existing_user = User.objects.filter(email=email).first()

            if not existing_user:
                # Create a new user if none exists
                existing_user = User.objects.create_user(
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
                    "user_email": existing_user.email,
                    "user_name": existing_user.name or existing_user.email,
                    "user_id": existing_user.id,
                },
                status=status.HTTP_200_OK,
            )

        except ValueError as e:
            return Response(
                {"error": "Invalid token"}, status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
