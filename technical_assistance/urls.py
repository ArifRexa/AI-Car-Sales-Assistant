# technical_assistance/urls.py
from django.urls import path
from .views import CallBookingCreateView

app_name = 'technical_assistance'

urlpatterns = [
    path('book-call/', CallBookingCreateView.as_view(), name='book_call'),
]