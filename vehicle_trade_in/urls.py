from django.urls import path
from . import views

urlpatterns = [
    path('chat/', views.ChatAPIView.as_view(), name='chat_api'),
    # path('contact-details/', views.ContactDetailsListAPIView.as_view(), name='contact_details_list'),
    path('trade-in-requests/', views.TradeInRequestListAPIView.as_view(), name='trade-in-requests'),
]