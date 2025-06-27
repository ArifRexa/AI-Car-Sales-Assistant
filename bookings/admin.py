from . import models
from django.contrib import admin
from unfold.admin import ModelAdmin

# admin.site.register(models.VehicleBooking)
# admin.site.register(models.TestDrive)
@admin.register(models.TestDrive)
class TestDriveAdmin(ModelAdmin):
    list_display = ('customer','vehicle','start_at','end_at')
    list_editable = ('start_at','end_at')

