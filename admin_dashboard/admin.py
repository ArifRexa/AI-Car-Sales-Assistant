from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import ChatbotPDF, ChatHistory, NewsLetter, NewsLetterAttachment
# Register your models here.
@admin.register(ChatbotPDF)
class ChatbotPDFAdmin(ModelAdmin):
    list_display = ('name', 'uploaded_at', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)

    def save_model(self, request, obj, form, change):
        # Ensure only one PDF is active at a time
        if obj.is_active:
            ChatbotPDF.objects.filter(is_active=True).exclude(id=obj.id).update(is_active=False)
        super().save_model(request, obj, form, change)


# admin.site.register(NewsLetter)
@admin.register(NewsLetter)
class NewsLetterAdmin(ModelAdmin):
    pass


# admin.site.register(NewsLetterAttachment)
@admin.register(NewsLetterAttachment)
class NewsLetterAttachmentAdmin(ModelAdmin):
    pass


@admin.register(ChatHistory)
class ChatHistoryAdmin(ModelAdmin):
    list_display = ('session_id', 'user', 'question', 'answer', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('session_id', 'question', 'answer')
    date_hierarchy = 'created_at'