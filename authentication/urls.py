from django.urls import path, include
from . import views
from rest_framework_simplejwt.views import (
    TokenRefreshView,
)
from drf_yasg.utils import swagger_auto_schema
from . import views
from rest_framework.routers import DefaultRouter


router = DefaultRouter(trailing_slash=False)

router.register("", views.ResetPasswordView, basename="reset_passwod")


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
        "google-url",
        views.GoogleLoginRedirectUrlView.as_view(),
        name="google_login_url",
    ),
    path(
        "google-call-back",
        views.GoogleLoginCallBackView.as_view(),
        name="google_call_back",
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
