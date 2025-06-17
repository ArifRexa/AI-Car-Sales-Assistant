from . import models
from django.contrib import admin



@admin.register(models.CallHistory)
class CallHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "user_name",
        "user_email",
        "call_status",
        "call_duration",
    )


admin.site.register(models.CallPurpose)
