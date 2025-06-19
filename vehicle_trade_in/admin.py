from django.contrib import admin
from vehicle_trade_in.models import TradeInRequest


@admin.register(TradeInRequest)
class TradeInRequestAdmin(admin.ModelAdmin):
    pass