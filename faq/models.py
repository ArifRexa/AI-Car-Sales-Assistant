from django.db import models
import requests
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

    # def get_faq_content(self):
    #     """Utility method to read FAQ file content (adjust based on file type)."""
    #     import os
    #     if self.faq_file and os.path.exists(self.faq_file.url):
    #         with open(self.faq_file.url, 'r', encoding='utf-8') as f:
    #             return f.read()
    #     return ""
    def get_faq_content(self):
        """Utility method to read FAQ file content from a URL (e.g., S3 presigned URL)."""
        if not self.faq_file:
            return ""

        try:
            response = requests.get(self.faq_file.url)
            response.raise_for_status()  # Raise an error for bad status codes
            return response.text
        except requests.RequestException as e:
            print(f"Error fetching file: {e}")
            return ""
