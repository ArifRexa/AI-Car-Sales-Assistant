from django.db import models
from config.mixins.models import BaseModel
from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver
from utils.calendar.calendar_func import (
    create_calendar_event,
    delete_calendar_event,
    update_calendar_event,
)
from django.db import transaction
from utils.bookings.emails import send_test_drive_booking_confirmation
from notification.models import Notification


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

    class Meta:
        verbose_name_plural = "Test Drives"
        verbose_name = "Test Drive"

    def __str__(self):
        return f"{self.customer.email} booked car, brand: {self.vehicle.brand}, model: {self.vehicle.model}"


# Signal for creating the calandar events for the test drives
# @receiver(post_save, sender=TestDrive)
# def create_calender_event_signal(sender, instance, created, **kwargs):
#     print("Post Save Executed")
#     if created and not instance.calendar_event_id:
#         try:
#             created_event = create_calendar_event(
#                 user_email=instance.customer.email,
#                 calendar_event_name=instance.calendar_event_name,
#                 start_at=instance.start_at,
#                 end_at=instance.end_at,
#             )
#             if created_event and created_event.get("id"):
#                 with transaction.atomic():
#                     # Update the instance directly
#                     instance.calendar_event_id = created_event["id"]
#                     instance.is_calender_event_created = True
#                     # Disable the signal temporarily, so that not triggered again is save
#                     post_save.disconnect(create_calender_event_signal, sender=TestDrive)
#                     instance.save()
#                     # Reconnect the signal
#                     post_save.connect(create_calender_event_signal, sender=TestDrive)
#                 print("✅ Calendar Event Created:", created_event)
#         except Exception as e:
#             print(f"❌ Calendar Event Creation Error: {str(e)}")

#     # Update the calandar event time and name.
#     else:
#         try:
#             updated_event = update_calendar_event(
#                 event_id=instance.calendar_event_id,
#                 calendar_event_name=instance.calendar_event_name,
#                 start_at=instance.start_at,
#                 # end_at=instance.end_at,
#             )
#             print("Updated Event", updated_event)
#         except Exception as e:
#             print(f"Calendar Event Update Error: {str(e)}")


# # delete the calandar event signal
# @receiver(post_delete, sender=TestDrive)
# def delete_calendar_event_signal(sender, instance, **kwargs):
#     if instance.calendar_event_id:
#         try:
#             delete_calendar_event(instance.calendar_event_id)
#         except Exception as e:
#             print(f"Calendar Event Deletion Error: {str(e)}")
#     print("Calendar ID not found for delete")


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
