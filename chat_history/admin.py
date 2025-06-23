from django.contrib import admin
from unfold.admin import ModelAdmin

from . import models


# admin.site.register(models.ChatHistory)
@admin.register(models.ChatHistory)
class ChatHistoryAdmin(ModelAdmin):
    pass
