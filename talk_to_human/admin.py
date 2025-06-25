from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from talk_to_human.models import Department, DepartmentEmployee, TalkToHumanBookings


# Register your models here.
@admin.register(TalkToHumanBookings)
class TalkToHumanBookingsAdmin(ModelAdmin):
    list_display = (
        "dealer",
        "customer",
        "preferred_date_time",
        "is_talked",
        "created_at",
    )
    # list_editable = ("preferred_date_time", "is_talked")


# Inline for DepartmentEmployee
class DepartmentEmployeeInline(
    TabularInline
):  # or admin.StackedInline for a different layout
    model = DepartmentEmployee
    extra = 1  # Number of empty forms to display


@admin.register(Department)
class DepartmentAdmin(ModelAdmin):
    inlines = [DepartmentEmployeeInline]
    list_display = ("dealer", "department_name", "department_email")
    list_filter = ("dealer",)
