from django.contrib import admin
from unfold.admin import ModelAdmin

from . import models


@admin.register(models.VehicleItemOrderPayment)
class VehicleItemOrderPaymentAdmin(ModelAdmin):
    pass


# from .models import Subscription

# # admin.site.register(Subscription)
# class SubscriptionAdmin(admin.ModelAdmin):
#     list_display = (
#         "email",
#         "plan",
#         "status",
#         "created_at",
#         "updated_at",
#     )
#     search_fields = ("user__email",)
#     list_filter = ("plan", "status")
#     ordering = ("created_at",)
#     list_per_page = 20
#     actions = ["make_active", "make_inactive"]
#     list_display_links = ("email", "plan")


# admin.site.register(Subscription, SubscriptionAdmin)
