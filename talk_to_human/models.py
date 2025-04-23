from django.db import models

from authentication.models import User
from config.mixins.models import BaseModel


# TODO will be removed
class OfficeContacts(BaseModel):
    department_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone_number = models.CharField(max_length=20)

    def __str__(self):
        return self.department_name


# TODO: will be added

# class Department(BaseModel):
#     # dealer
#     dealer = models.ForeignKey(
#         "authentication.Dealer",
#         related_name="dealer_department",
#         on_delete=models.CASCADE,
#         null=True,
#         blank=True,
#     )
#     department_name = models.CharField(max_length=512)
#     department_email = models.EmailField(null=True, blank=True)
#     department_phone_number = models.CharField(max_length=15)

#     def __str__(self):
#         return str(self.department_name)


# TODO: model name should be TalkToHumanBookings
class CallLog(BaseModel):
    # TODO: will be added.
    # dealer = models.ForeignKey(
    #     "authentication.Dealer",
    #     related_name="dealer_talk_to_human_bookings",
    #     on_delete=models.CASCADE,
    #     null=True,
    #     blank=True,
    # )
    # customer = models.ForeignKey(
    #     "authentication.Customer",
    #     related_name="customer_talk_to_human_bookings",
    #     on_delete=models.CASCADE,
    #     null=True,
    #     blank=True,
    # )

    # will be removed
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True)
    phone_number = models.CharField(max_length=20, blank=True, default="N/A")

    preferred_date_time = models.DateTimeField(null=True, blank=True)

    # TODO: will be removed.
    preferred_time = models.CharField(max_length=20, blank=True, default="N/A")
    urgency = models.CharField(max_length=10, blank=True, default="Normal")
    department = models.CharField(max_length=100, blank=True, default="N/A")

    # TODO: will be added
    # department = models.ForeignKey(Department, null=True, blank=True, related_name="")
    # is_talked = models.BooleanField(default=False)

    # TODO: will be removed
    department_contact = models.CharField(max_length=20, blank=True, default="N/A")

    def __str__(self):
        return f"TalkToHumanBookings {self.id} - {self.department}"

    class Meta:
        verbose_name = "Call Log"
        verbose_name_plural = "Call Logs"
