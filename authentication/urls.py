from django.urls import include, path
from drf_yasg.utils import swagger_auto_schema
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenRefreshView,
)

from . import views

name = "authentication"
router = DefaultRouter(trailing_slash=False)

router.register("", views.ResetPasswordView, basename="reset_password")


urlpatterns = [
    path(
        "access-token",
        swagger_auto_schema(tags=["Authentication"], method="post")(
            views.CustomTokenObtainPairView.as_view()
        ),
        name="token_obtain_pair",
    ),
    path("refresh-token", TokenRefreshView.as_view(), name="token_refresh"),
    # path(
    #     "user-registration",
    #     views.UserRegistrationView.as_view(),
    #     name="user_registration",
    # ),
    path(
        "dealer-registration",
        views.DealerRegistrationView.as_view(),
        name="user_registration",
    ),
    path(
        "email-verify",
        views.RegistrationEmailVerificationView.as_view(),
        name="email_verify",
    ),
    path(
        "resend-email-verification",
        views.ResendEmailVerificationView.as_view(),
        name="resend_email_verification",
    ),
    path(
        "update-profile",
        views.UserProfileUpdateView.as_view(),
        name="user_profile_update",
    ),
    path(
        "update-dealer-business-profile",
        views.DealerBusinessProfileInformationUpdateView.as_view(),
        name="update_dealer_business_profile",
    ),
    path(
        "user-google-login",
        views.UserGoogleLoginView.as_view(),
        name="user_google_login",
    ),
    path("dealers-list", views.DealerListAPIView.as_view(), name="dealers_list"),
    path(
        "notification-settings-configuration",
        views.DealerNotificationSettingsConfiguration.as_view(),
        name="dealer_notification_settings_configuration",
    ),
    path("password-change", views.ChangePasswordView.as_view(), name="change_password"),
    path("", include(router.urls)),
]
