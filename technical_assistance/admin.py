# technical_assistance/admin.py
from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import TechnicalVisitBooking


@admin.register(TechnicalVisitBooking)
class TechnicalVisitBookingAdmin(ModelAdmin):
    list_display = ("dealer", "customer", "prefered_time", "visit_reason", "created_at")
    # list_editable = ("prefered_time", "visit_reason")
    search_fields = ("dealer__name", "customer__name", "visit_reason")
