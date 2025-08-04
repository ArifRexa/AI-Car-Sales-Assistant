from django.db import models
from django.db import transaction
from django.dispatch import receiver
from config.mixins.models import BaseModel
from dealer_dashboard.constant import MediumChoices
from notification.models import Notification
from django.db.models.signals import pre_save, post_save, post_delete
from utils.bookings.emails import send_test_drive_booking_confirmation
from utils.calendar.calendar_func import (
    create_calendar_event,
    delete_calendar_event,
    update_calendar_event,
)


class TestDrive(BaseModel):
    """Vehicle Test drive Booking Model and clander event handling"""

    calendar_event_name = models.CharField(max_length=255, db_index=True)
    calendar_event_id = models.CharField(
        max_length=255, db_index=True, null=True, blank=True
    )
    # TODO: will be added
    dealer = models.ForeignKey(
        "authentication.Dealer",
        related_name="dealer_test_drive",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    customer = models.ForeignKey(
        "authentication.Customer",
        related_name="customer_test_drive",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )

    vehicle = models.ForeignKey(
        "inventory.VehicleDetails",
        related_name="vehicle_bookings",
        on_delete=models.CASCADE,
    )

    start_at = models.DateTimeField(db_index=True)
    end_at = models.DateTimeField(db_index=True)

    booking_status_choices = [
        # ("pending", "Pending"),
        ("approved", "Approved"),
        ("failed", "Failed"),
        ("completed", "Completed"),
    ]
    booking_status = models.CharField(
        max_length=12, choices=booking_status_choices, default="approved", db_index=True
    )

    is_calender_event_created = models.BooleanField(default=False)
    medium = models.CharField(
        max_length=10, choices=MediumChoices.choices, null=True, default=MediumChoices.TEXT
    )
    is_customer_cancelled = models.BooleanField(default=False)
    cancel_reason = models.CharField(max_length=255, null=True, blank=True)

    def save(self, *args, **kwargs):
        # if not self.calendar_event_id:
        #     self.calendar_event_id = create_calendar_event(
        #         self.calendar_event_name, self.start_at, self.end_at
        #     )
        super().save(*args, **kwargs)

    class Meta:
        verbose_name_plural = "Test Drives"
        verbose_name = "Test Drive"

    def __str__(self):
        return f"{self.customer.email} booked car, brand: {self.vehicle.brand}, model: {self.vehicle.model}"


@receiver(post_save, sender=TestDrive)
def send_booking_confirmation(sender, instance, created, **kwargs):
    try:
        if created and instance.customer:
            prefered_time = instance.start_at if instance.start_at else None
            # Send test drive booking confirmation email
            send_test_drive_booking_confirmation(
                instance.dealer.user, instance.customer, instance.vehicle, prefered_time
            )
    except Exception as e:
        # log the error
        print(str(e))


@receiver(post_save, sender=TestDrive)
def create_notification(sender, instance, created, **kwargs):
    try:
        if created:
            email = instance.customer.email if instance.customer.email else "User"
            message = f"Test drive booked by {email}"
            Notification.objects.create(
                notification_type="TEST_DRIVE",
                message=message,
                dealer=instance.dealer if instance.dealer else None,
                content_object=instance,
            )
    except Exception as e:
        # log the error
        print(str(e))
