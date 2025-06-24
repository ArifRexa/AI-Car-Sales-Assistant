from . import models
from unfold.admin import ModelAdmin
from django.contrib import admin

@admin.register(models.FAQFile)
class FAQFileAdmin(ModelAdmin):
    pass
