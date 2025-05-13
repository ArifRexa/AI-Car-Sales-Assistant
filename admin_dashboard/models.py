from django.db import models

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