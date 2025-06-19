from . import models
from django.contrib import admin

# admin.site.register(models.VehicleBooking)
# admin.site.register(models.TestDrive)
@admin.register(models.TestDrive)
class TestDriveAdmin(admin.ModelAdmin):
    list_display = ('customer','vehicle','start_at','end_at')
    list_editable = ('start_at','end_at')

