from django.contrib import admin
from unfold.admin import ModelAdmin

from vehicle_trade_in.models import TradeInRequest


@admin.register(TradeInRequest)
class TradeInRequestAdmin(ModelAdmin):
    list_display = ("dealer", "model", "customer", "created_at")
