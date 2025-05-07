# technical_assistance/models.py

from django.db import models
from django.core.exceptions import ValidationError
import datetime
from authentication.models import User, Dealer
from config.mixins.models import BaseModel
from utils.technical_assistance.emails import send_technical_visit_booking_confirmation
from django.db.models.signals import post_save
from django.dispatch import receiver


def validate_call_time(value):
    """Ensure the call time is between 9 AM and 6 PM and aligns with 5-minute intervals."""
    start_time = datetime.time(9, 0)  # 9:00 AM
    end_time = datetime.time(18, 0)  # 6:00 PM

    if not (start_time <= value <= end_time):
        raise ValidationError("Call time must be between 9:00 AM and 6:00 PM.")

    minutes = value.minute
    if minutes % 5 != 0:
        raise ValidationError(
            "Call time must be in 5-minute intervals (e.g., 9:00, 9:05, 9:10)."
        )


# TODO: will be removed
# class DealerLocation(models.Model):
#     name = models.CharField(max_length=50, unique=True)
#     address = models.CharField(max_length=255)
#     latitude = models.FloatField()
#     longitude = models.FloatField()

#     def __str__(self):
#         return self.name


# TODO: will be removed
# class CallBooking(BaseModel):
#     user = models.ForeignKey(
#         User, on_delete=models.CASCADE, related_name="call_bookings"
#     )
#     customer_phone = models.CharField(max_length=15)  # Adjust length as needed
#     call_start_time = models.TimeField(
#         validators=[validate_call_time]
#     )  # Time of the call
#     call_end_time = models.TimeField(
#         editable=False
#     )  # Auto-calculated as start + 5 minutes
#     call_date = models.DateField()  # Date of the call
#     dealer = models.CharField(max_length=50)
#     # dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE)

#     def save(self, *args, **kwargs):
#         """Automatically set call_end_time as 5 minutes after call_start_time."""
#         if self.call_start_time:
#             start_datetime = datetime.datetime.combine(
#                 self.call_date, self.call_start_time
#             )
#             end_datetime = start_datetime + datetime.timedelta(minutes=5)
#             self.call_end_time = end_datetime.time()
#         super().save(*args, **kwargs)

#     def __str__(self):
#         return f"Call for {self.customer_phone} on {self.call_date} at {self.call_start_time}"

#     class Meta:
#         unique_together = (
#             "call_date",
#             "call_start_time",
#             "dealer",
#         )  # Prevent overlapping bookings


# TODO: will be added
# Technical Visit
class TechnicalVisitBooking(BaseModel):
    dealer = models.ForeignKey(
        "authentication.Dealer",
        related_name="dealer_technical_visits",
        on_delete=models.CASCADE,
    )
    customer = models.ForeignKey(
        "authentication.Customer",
        related_name="customer_technical_visits",
        on_delete=models.CASCADE,
    )
    prefered_time = models.DateTimeField(null=True, blank=True)
    visit_reason = models.TextField()
    booking_calendar_id = models.TextField(null=True, blank=True)
    is_visited = models.BooleanField(default=False)


@receiver(post_save, sender=TechnicalVisitBooking)
def send_booking_confirmation(sender, instance, created, **kwargs):
    if created and instance.customer:
        # Send booking confirmation email.
        prefered_time = instance.prefered_time if instance.prefered_time else None

        send_technical_visit_booking_confirmation(
            instance.id,
            instance.dealer.user,
            instance.customer,
            instance.visit_reason,
            prefered_time,
        )
