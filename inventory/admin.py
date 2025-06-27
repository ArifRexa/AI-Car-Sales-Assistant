from django.contrib import admin
from unfold.admin import ModelAdmin

from . import models


# admin.site.register(models.VehicleDetails)
@admin.register(models.VehicleDetails)
class VehicleDetailsAdmin(ModelAdmin):
    list_display = ("brand", "model", "year", "dealer")
    list_filter = ("brand", "model", "year", "dealer")
    exclude = ("mileage",)


@admin.register(models.VehicleItemInventory)
class VehicleItemInventoryAdmin(ModelAdmin):
    list_display = ("price", "dealer")


@admin.register(models.DealerVehicleInventoryFile)
class DealerVehicleInventoryFileAdmin(ModelAdmin):
    list_display = ("dealer", "file", "is_extracted_to_db")
    list_filter = ("dealer", "is_extracted_to_db")
