from django.db import models
from authentication.models import User
from config.mixins.models import BaseModel


class Department(BaseModel):
    # dealer
    dealer = models.ForeignKey(
        "authentication.Dealer",
        related_name="dealer_department",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    department_name = models.CharField(max_length=512)
    department_email = models.EmailField(null=True, blank=True)
    department_phone_number = models.CharField(max_length=15)

    def __str__(self):
        return str(self.department_name)


class TalkToHumanBookings(BaseModel):
    dealer = models.ForeignKey(
        "authentication.Dealer",
        related_name="dealer_talk_tohuman_bookings",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    customer = models.ForeignKey(
        "authentication.Customer",
        related_name="customer_talk_tohuman_bookings",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    preferred_date_time = models.DateTimeField(null=True, blank=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="dealers_department_TalkToHumanBookings"
    )
    is_talked = models.BooleanField(default=False)

    def __str__(self):
        return f"TalkToHumanBookings {self.department}"
