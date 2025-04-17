from django.contrib import admin
from . import models

admin.site.register(models.VehicleDetails)
admin.site.register(models.VehicleItemInventory)
admin.site.register(models.DealerVehicleInventoryFile)
