from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.crypto import get_random_string
from django.utils.translation import gettext_lazy as _
from djstripe.models import Subscription

from authentication.models import Dealer
from config.mixins.models import BaseModel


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

            message = (
                f"New support ticket created by {instance.dealer.user.name}"
            )

            # Create Notifications.
            Notification.objects.create(
                notification_type="SUPPORT_TICKET",
                message=message,
                content_object=instance,
                is_admin_notification=True,
            )


class TalkTimeBalanceType(models.TextChoices):
    """Talk time transaction types."""

    BUY = "buy", _("Buy")
    SPEND = "spend", _("Spend")


class TalkTimeTransaction(models.Model):
    """Tracks dealer's talk time buying and spending history."""

    dealer = models.ForeignKey(
        "authentication.Dealer",
        on_delete=models.CASCADE,
        related_name="talk_time_transactions",
    )
    type = models.CharField(max_length=10, choices=TalkTimeBalanceType.choices)
    minutes = models.DurationField()
    description = models.TextField(blank=True, null=True)
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name="talk_time_transactions",
        blank=True,
        null=True,
    )

    def __str__(self):
        return f"{self.dealer.name} - {self.get_type_display()} {self.minutes} minutes"


# create signal for talk time transaction
@receiver(post_save, sender=Subscription)
def create_talk_time_transaction_notification(
    sender, instance, created, **kwargs
):
    """Create a talk time transaction when a subscription is created."""
    if not isinstance(instance, Subscription):
        return
    
    minutes_limit = {
        "basic": 1200,
        "enterprise": 5000,
        "quick_boost": 150,
        "dealer_max": 600,
        "power_pack": 2000,
    }

    if not instance.items.exists():
        return 
    product = instance.items.first().product
    product_name = product.name.lower().replace(" ", "_")
    if created:
        TalkTimeTransaction.objects.create(
            dealer=instance.customer.dealer,
            type=TalkTimeBalanceType.BUY,
            minutes=minutes_limit.get(product_name,0),
            subscription=instance,
            description=f"Talk time added for subscription {instance.id}",
        )
