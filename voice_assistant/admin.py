from django.contrib import admin
from unfold.admin import ModelAdmin

from . import models


@admin.register(models.CallHistory)
class CallHistoryAdmin(ModelAdmin):
    list_display = (
        "user_name",
        "user_email",
        "call_status",
        "call_duration",
    )


# admin.site.register(models.CallPurpose)
@admin.register(models.CallPurpose)
class CallPurposeAdmin(ModelAdmin):
    pass
