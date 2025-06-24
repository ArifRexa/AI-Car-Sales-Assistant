from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Notification, NotificationCount

@admin.register(Notification)
class NotificationAdmin(ModelAdmin):
    pass
    

@admin.register(NotificationCount)
class NotificationCountAdmin(ModelAdmin):
    pass
