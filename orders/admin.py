from django.contrib import admin
from unfold.admin import ModelAdmin

from . import models


@admin.register(models.VehicleItemOrder)
class VehicleItemOrderAdmin(ModelAdmin):
    pass


@admin.register(models.VehicleItemOrderDetail)
class VehicleItemOrderDetailAdmin(ModelAdmin):
    pass
