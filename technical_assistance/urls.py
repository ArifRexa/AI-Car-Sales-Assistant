# technical_assistance/urls.py
from django.urls import path
from .views import CallBookingCreateView, AppointmentChatAPIView

app_name = "technical_assistance"

urlpatterns = [
    path(
        "v1/appointment-chat/",
        AppointmentChatAPIView.as_view(),
        name="appointment_chat",
    ),
    # path('book-call/', CallBookingCreateView.as_view(), name='book_call'),
]
