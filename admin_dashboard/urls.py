# admin_dashboard/urls.py
from django.urls import path
from .views import LastMonthDealersCountAPIView, AIPickedCallDurationAPIView, TotalDealersCountAPIView

app_name = 'admin_dashboard'

urlpatterns = [
    path('dealers/total-count/', TotalDealersCountAPIView.as_view(), name='total-dealers-count'),
    path('dealers/last-month-count/', LastMonthDealersCountAPIView.as_view(), name='last-month-dealers-count'),
    path('calls/ai-picked-duration/', AIPickedCallDurationAPIView.as_view(), name='ai-picked-call-duration'),
]
