from django.db import models

from authentication.models import User
from config.mixins.models import BaseModel

class CallLog(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True)
    phone_number = models.CharField(max_length=20, blank=True, default="N/A")
    preferred_time = models.CharField(max_length=20, blank=True, default="N/A")
    urgency = models.CharField(max_length=10, blank=True, default="Normal")
    department = models.CharField(max_length=100, blank=True, default="N/A")
    department_contact = models.CharField(max_length=20, blank=True, default="N/A")

    def __str__(self):
        return f"CallLog {self.id} - {self.department}"

    class Meta:
        verbose_name = "Call Log"
        verbose_name_plural = "Call Logs"


class OfficeContacts(BaseModel):
    department_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone_number = models.CharField(max_length=20)

    def __str__(self):
        return self.department_name