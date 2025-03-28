from django.contrib import admin
from . import models

admin.site.register(models.VehicleItemOrderPayment)
from .models import Subscription

admin.site.register(Subscription)