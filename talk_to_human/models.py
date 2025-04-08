from django.db import models


class CallLog(models.Model):
    phone_number = models.CharField(max_length=20, blank=True, default="N/A")
    preferred_time = models.CharField(max_length=20, blank=True, default="N/A")
    urgency = models.CharField(max_length=10, blank=True, default="Normal")
    department = models.CharField(max_length=100, blank=True, default="N/A")
    department_contact = models.CharField(max_length=20, blank=True, default="N/A")
    chat_time = models.DateTimeField(
        auto_now_add=True
    )  # Automatically set to creation time

    def __str__(self):
        return f"CallLog {self.id} - {self.department} at {self.chat_time}"

    class Meta:
        verbose_name = "Call Log"
        verbose_name_plural = "Call Logs"


class OfficeContacts(models.Model):
    department_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone_number = models.CharField(max_length=20)

    def __str__(self):
        return self.department_name
