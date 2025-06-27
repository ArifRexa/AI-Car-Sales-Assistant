from django.db import models


class MediumChoices(models.TextChoices):
    TEXT = "text", "Text"
    CALL = "call", "Call"