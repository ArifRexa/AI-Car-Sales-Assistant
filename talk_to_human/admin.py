from django.contrib import admin

from talk_to_human.models import CallLog, OfficeContacts


# Register your models here.
@admin.register(CallLog)
class CallLogAdmin(admin.ModelAdmin):
    pass


@admin.register(OfficeContacts)
class OfficeContactsAdmin(admin.ModelAdmin):
    pass