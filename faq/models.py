from django.db import models
from authentication.models import Dealer
from config.mixins.models import BaseModel


# Create your models here.
class FAQFile(BaseModel):
    """This model will store all the files for FAQ data. Only admin can upload these files."""

    dealer = models.ForeignKey(
        Dealer,
        related_name="dealer_faqs",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=512, null=True, blank=True)
    faq_file = models.FileField(upload_to="faq_files/")
    is_embedded = models.BooleanField(default=False)

    def get_faq_content(self):
        """Utility method to read FAQ file content (adjust based on file type)."""
        import os
        if self.faq_file and os.path.exists(self.faq_file.path):
            with open(self.faq_file.path, 'r', encoding='utf-8') as f:
                return f.read()
        return ""
