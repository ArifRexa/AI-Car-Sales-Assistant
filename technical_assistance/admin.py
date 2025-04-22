# technical_assistance/admin.py
from django.contrib import admin
from .models import CallBooking, DealerLocation


@admin.register(CallBooking)
class CallBookingAdmin(admin.ModelAdmin):
    list_display = ('user', 'customer_phone', 'call_date', 'call_start_time', 'call_end_time', 'dealer', 'created_at')
    list_filter = ('call_date', 'dealer')
    search_fields = ('customer_phone', 'dealer')

@admin.register(DealerLocation)
class DealerLocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'address', 'latitude', 'longitude')
    list_filter = ('name', )