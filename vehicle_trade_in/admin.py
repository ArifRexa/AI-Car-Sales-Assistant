from django.contrib import admin

from vehicle_trade_in.models import ContactDetails, TradeInRequest


# Register your models here.
@admin.register(ContactDetails)
class VehicleTradeInAdmin(admin.ModelAdmin):
    pass


@admin.register(TradeInRequest)
class TradeInRequestAdmin(admin.ModelAdmin):
    pass