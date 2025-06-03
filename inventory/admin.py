from django.contrib import admin
from . import models

# admin.site.register(models.VehicleDetails)
@admin.register(models.VehicleDetails)
class VehicleDetailsAdmin(admin.ModelAdmin):
    list_display = ('brand', 'model', 'year', 'mileage', 'price', 'dealer')
    list_filter = ('brand', 'model', 'year', 'dealer')

admin.site.register(models.VehicleItemInventory)
admin.site.register(models.DealerVehicleInventoryFile)
