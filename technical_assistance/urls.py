# technical_assistance/urls.py
from django.urls import path
from .views import VisitBookingAPIView, DealerTechnicalVisitsView, TechnicalVisitStatusUpdateView

app_name = "technical_assistance"

urlpatterns = [
    path("technical-visit/", VisitBookingAPIView.as_view(), name="book_visit"),
    path("dealer-dashboard/technical-visits/", DealerTechnicalVisitsView.as_view(), name='dealer-technical-visits'),
    path("dealer-dashboard/technical-visits/<int:id>/status/", TechnicalVisitStatusUpdateView.as_view(), name='technical-visit-status-update'),
]
