from . import models
from django.contrib import admin

# admin.site.register(models.VehicleDetails)
@admin.register(models.VehicleDetails)
class VehicleDetailsAdmin(admin.ModelAdmin):
    list_display = ('brand', 'model', 'year', 'dealer')
    list_filter = ('brand', 'model', 'year', 'dealer')
    exclude = ('mileage',)

admin.site.register(models.VehicleItemInventory)
admin.site.register(models.DealerVehicleInventoryFile)
