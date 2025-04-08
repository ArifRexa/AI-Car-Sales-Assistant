from django.db import models
from config.mixins.models import BaseModel
from authentication.models import Dealer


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
