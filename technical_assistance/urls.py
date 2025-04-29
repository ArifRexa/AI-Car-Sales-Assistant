# technical_assistance/urls.py
from django.urls import path
from .views import VisitBookingAPIView

app_name = 'technical_assistance'

urlpatterns = [
    
    path('book-a-visit/', VisitBookingAPIView.as_view(), name='book_visit'),
]