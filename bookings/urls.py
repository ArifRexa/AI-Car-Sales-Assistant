from django.urls import path
from bookings.views import TestDriveAPIView


app_name = "bookings"

urlpatterns = [
    path("test-drive/", TestDriveAPIView.as_view(), name="test-drive"),
]