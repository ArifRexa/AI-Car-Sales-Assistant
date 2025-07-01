import os

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions

SWAGGER_BASE_URL = os.getenv("SWAGGER_BASE_URL", "http://localhost:8080")

# Swagger schema view settings and info
schema_view = get_schema_view(
    openapi.Info(
        title="AI Assistant API",
        default_version="v1",
        description="My API description",
        terms_of_service="https://www.example.com/terms/",
        contact=openapi.Contact(email="contact@example.com"),
        license=openapi.License(name="Awesome License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
    url=SWAGGER_BASE_URL,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "docs/",
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
    path("redoc/", schema_view.with_ui("redoc", cache_timeout=0), name="schema-redoc"),
    # path("", lambda request: redirect("docs/")),
    path(
        "api/",
        include(("authentication.urls", "authentication"), namespace="authentication"),
    ),
    path("api/", include(("inventory.urls", "invenory"), namespace="inventory")),
    path(
        "api/", include(("notification.urls", "notification"), namespace="notification")
    ),
    path("api/", include(("payments.urls", "payments"), namespace="payments")),
    path(
        "api/",
        include(
            ("voice_assistant.urls", "voice_assistant"), namespace="Voice Assistant"
        ),
    ),
    path(
        "api/",
        include(("multi_agent.urls", "multi_agent"), namespace="Chat Application"),
    ),
    path(
        "api/",
        include(("faq.urls", "faq"), namespace="FAQ API's"),
    ),
    path("accounts/", include("allauth.urls")),
    path(
        "api/",
        include(
            ("technical_assistance.urls", "technical_assistance"),
            namespace="Technical Assistance",
        ),
    ),
    path(
        "api/",
        include(("talk_to_human.urls", "talk_to_human"), namespace="Talk To Human"),
    ),
    path(
        "api/",
        include(
            ("vehicle_trade_in.urls", "vehicle_trade_in"), namespace="Vehicle Trade in"
        ),
    ),
    path("stripe/", include("djstripe.urls", namespace="djstripe")),
    path(
        "api/admin-dashboard/",
        include("admin_dashboard.urls", namespace="admin_dashboard"),
    ),
    path(
        "api/dealer-dashboard/",
        include("dealer_dashboard.urls", namespace="dealer_dashboard"),
    ),
    path("api/bookings/", include("bookings.urls", namespace="bookings")),
]
# Serve static/media files in development mode
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
