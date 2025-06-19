from django.contrib import admin

from .models import DealerSupportTicket, TalkTimeBalance, TalkTimeTransaction


# Register your models here.
@admin.register(DealerSupportTicket)
class DealerSupportTicketAdmin(admin.ModelAdmin):
    list_display = (
        "ticket_id",
        "dealer",
        "subject",
        "status",
        "created_at",
    )
    list_filter = ("status",)
    ordering = ("-created_at",)
    readonly_fields = ("ticket_id",)


admin.site.register(TalkTimeTransaction)
admin.site.register(TalkTimeBalance)
