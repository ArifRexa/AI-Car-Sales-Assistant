from django.urls import path
from . import views
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from drf_yasg.utils import swagger_auto_schema
from . import views

urlpatterns = [
    path(
        "access-token",
        swagger_auto_schema(tags=["Authentication"], method="post")(
            views.CustomTokenObtainPairView.as_view()
        ),
        name="token_obtain_pair",
    ),
    path("refresh-token", TokenRefreshView.as_view(), name="token_refresh"),
    path(
        "user-registration",
        views.UserRegistrationView.as_view(),
        name="user_registration",
    ),
    path(
        "user-google-login",
        views.UserGoogleLoginView.as_view(),
        name="user_google_login",
    ),
]
