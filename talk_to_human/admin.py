from django.contrib import admin

from talk_to_human.models import Department, TalkToHumanBookings


# Register your models here.
@admin.register(TalkToHumanBookings)
class TalkToHumanBookingsAdmin(admin.ModelAdmin):
    list_display = ('dealer', 'customer', 'preferred_date_time', 'is_talked', 'created_at')


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("dealer", 'department_name', 'department_email', 'department_phone_number')
    list_filter = ('dealer',)