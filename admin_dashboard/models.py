from django.db import models

from authentication.models import User

# Create your models here.
class ChatbotPDF(models.Model):
    name = models.CharField(max_length=255, help_text="Name or description of the PDF")
    pdf_file = models.FileField(upload_to='chatbot_pdfs/', help_text="Upload the PDF file for the chatbot")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True, help_text="Set to True to use this PDF for the chatbot")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Chatbot PDF"
        verbose_name_plural = "Chatbot PDFs"


class ChatHistory(models.Model):
    session_id = models.CharField(max_length=36, db_index=True, help_text="Unique session ID for unregistered users")
    user = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="admin_bot_dealer_chat_history"
    )
    question = models.TextField()
    answer = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Chat {self.session_id} - {self.question[:50]}"