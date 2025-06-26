# technical_assistance/models.py
import datetime
from django.db import models
from django.dispatch import receiver
from config.mixins.models import BaseModel
from dealer_dashboard.constant import MediumChoices
from notification.models import Notification
from authentication.models import User, Dealer
from django.db.models.signals import post_save
from django.core.exceptions import ValidationError
from utils.technical_assistance.emails import send_technical_visit_booking_confirmation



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
    medium = models.CharField(
        max_length=10, choices=MediumChoices.choices, null=True, default=MediumChoices.TEXT
    )
    is_customer_cancelled = models.BooleanField(default=False)
    cancel_reason = models.CharField(max_length=255, null=True, blank=True)
    


@receiver(post_save, sender=TechnicalVisitBooking)
def send_booking_confirmation(sender, instance, created, **kwargs):
    try:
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
    except Exception as e:
        # Log error
        print(str(e))


@receiver(post_save, sender=TechnicalVisitBooking)
def create_notification(sender, instance, created, **kwargs):
    if created:
        email = instance.customer.email if instance.customer.email else "User"
        message = f"Technical assistance appointment booked by {email}"
        Notification.objects.create(
            notification_type="TECHNICAL_ASSISTANCE",
            message=message,
            dealer=instance.dealer if instance.dealer else None,
            content_object=instance,
        )
