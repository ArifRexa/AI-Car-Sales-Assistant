from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import DealerSupportTicket, TalkTimeBalance, TalkTimeTransaction


# Register your models here.
@admin.register(DealerSupportTicket)
class DealerSupportTicketAdmin(ModelAdmin):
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


# admin.site.register(TalkTimeTransaction)
@admin.register(TalkTimeTransaction)
class TalkTimeTransactionAdmin(ModelAdmin):
    pass


@admin.register(TalkTimeBalance)
class TalkTimeBalanceAdmin(ModelAdmin):
    pass
