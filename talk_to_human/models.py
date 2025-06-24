from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from config.mixins.models import BaseModel
from notification.models import Notification
from utils.talk_to_human.emails import send_talk_to_human_booking_confirmation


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
    # department_phone_number = models.CharField(max_length=15)

    def __str__(self):
        return str(self.department_name)


# DepartmentEmployee Model
class DepartmentEmployee(models.Model):
    department = models.ForeignKey(
        Department,
        related_name="employees",
        on_delete=models.CASCADE,
    )
    name = models.CharField(max_length=255)
    ROUTING_TYPE_CHOICES = [
        ("MOBILE", "Mobile"),
        ("OFFICE", "Office"),
    ]
    routing_type = models.CharField(
        max_length=10,
        choices=ROUTING_TYPE_CHOICES,
        default="MOBILE",
    )
    phone_number = models.CharField(max_length=15)

    def __str__(self):
        return f"{self.name} ({self.routing_type})"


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
        related_name="dealers_department_TalkToHumanBookings",
    )
    is_talked = models.BooleanField(default=False)

    def __str__(self):
        return f"TalkToHumanBookings {self.department}"

    class Meta:
        verbose_name = "Talk to Human Booking"
        verbose_name_plural = "Talk to Human Bookings"


@receiver(post_save, sender=TalkToHumanBookings)
def send_booking_confirmation(sender, instance, created, **kwargs):
    try:
        if created and instance.customer:
            prefered_time = (
                instance.preferred_date_time if instance.preferred_date_time else None
            )

            # Send booking confirmation email.
            send_talk_to_human_booking_confirmation(instance.customer, prefered_time)

    except Exception as e:
        # Log error
        print(str(e))


@receiver(post_save, sender=TalkToHumanBookings)
def create_notification(sender, instance, created, **kwargs):
    if created:
        email = instance.customer.email if instance.customer.email else "User"
        message = f"Talk-to-human appointment booked by {email}"
        Notification.objects.create(
            notification_type="TALK_TO_HUMAN",
            message=message,
            dealer=instance.dealer if instance.dealer else None,
            content_object=instance,
        )
