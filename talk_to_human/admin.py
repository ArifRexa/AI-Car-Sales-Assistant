from django.contrib import admin

from talk_to_human.models import CallLog, OfficeContacts


# Register your models here.
@admin.register(CallLog)
class CallLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone_number', 'preferred_time', 'urgency', 'department', 'department_contact', 'created_at')


@admin.register(OfficeContacts)
class OfficeContactsAdmin(admin.ModelAdmin):
    pass