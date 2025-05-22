from django.contrib import admin

from talk_to_human.models import Department, TalkToHumanBookings, DepartmentEmployee


# Register your models here.
@admin.register(TalkToHumanBookings)
class TalkToHumanBookingsAdmin(admin.ModelAdmin):
    list_display = ('dealer', 'customer', 'preferred_date_time', 'is_talked', 'created_at')
    list_editable = ("preferred_date_time", "is_talked")


# Inline for DepartmentEmployee
class DepartmentEmployeeInline(admin.TabularInline):  # or admin.StackedInline for a different layout
    model = DepartmentEmployee
    extra = 1  # Number of empty forms to display

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    inlines = [DepartmentEmployeeInline]
    list_display = ("dealer", 'department_name', 'department_email')
    list_filter = ('dealer',)