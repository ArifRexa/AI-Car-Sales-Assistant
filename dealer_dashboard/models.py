import string
import random
from django.db import models
from django.dispatch import receiver
from config.mixins.models import BaseModel
from authentication.models import User, Dealer
from django.db.models.signals import post_save
from django.utils.crypto import get_random_string


# Create your models here.
class DealerSupportTicket(BaseModel):
    PROBLEM_STATUS = (
        ("open", "Open"),
        ("in_progress", "In Progress"),
        ("resolved", "Resolved"),
        ("closed", "Closed"),
    )
    dealer = models.ForeignKey(
        Dealer,
        related_name="dealer_support_ticket",
        on_delete=models.CASCADE,
    )
    ticket_id = models.CharField(max_length=8, unique=True, editable=False)
    subject = models.CharField(max_length=255)
    description = models.TextField()
    status = models.CharField(
        max_length=50,
        choices=PROBLEM_STATUS,
        default="open",
    )

    def save(self, *args, **kwargs):
        """Override save method to generate ticket_id if not set."""
        if not self.ticket_id:
            self.ticket_id = get_random_string(8)
        super().save(*args, **kwargs)


@receiver(post_save, sender=DealerSupportTicket)
def create_notification(sender, instance, created, **kwargs):
    if created:
        if instance.dealer:
            from notification.models import Notification

            message = f"New support ticket created by {instance.dealer.user.name}"

            # Create Notifications.
            Notification.objects.create(
                notification_type="SUPPORT_TICKET",
                message=message,
                content_object=instance,
                is_admin_notification=True,
            )
