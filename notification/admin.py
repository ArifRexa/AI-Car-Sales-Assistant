from django.contrib import admin
from .models import Notification, NotificationCount

admin.site.register(Notification)
admin.site.register(NotificationCount)
