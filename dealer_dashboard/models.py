from datetime import timedelta
import string
import random
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.crypto import get_random_string
from django.utils.translation import gettext_lazy as _
from djstripe.models import Subscription

from authentication.models import Dealer
from config.mixins.models import BaseModel
from voice_assistant.models import CallHistory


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


class TalkTimeBalanceType(models.TextChoices):
    """Talk time transaction types."""

    BUY = "buy", _("Buy")
    SPEND = "spend", _("Spend")
    CHANGE_SUBSCRIPTION = "change_subscription", _("Change Subscription")


class TalkTimeTransaction(models.Model):
    """Tracks dealer's talk time buying and spending history."""

    dealer = models.ForeignKey(
        "authentication.Dealer",
        on_delete=models.CASCADE,
        related_name="talk_time_transactions",
    )
    type = models.CharField(max_length=20, choices=TalkTimeBalanceType.choices)
    minutes = models.DurationField(default=0)
    description = models.TextField(blank=True, null=True)
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name="talk_time_transactions",
        blank=True,
        null=True,
    )
    call_history = models.OneToOneField(
        CallHistory,
        on_delete=models.CASCADE,
        related_name="talk_time",
        blank=True,
        null=True,
    )

    def __str__(self):
        return f"{self.dealer.user.name} - {self.get_type_display()} {self.minutes} minutes"


class TalkTimeBalance(BaseModel):
    dealer = models.OneToOneField(
        "authentication.Dealer",
        on_delete=models.CASCADE,
        related_name="talk_time_balance",
    )
    talk_time = models.ForeignKey(
        TalkTimeTransaction,
        on_delete=models.CASCADE,
        related_name="talk_time_balance",
        blank=True,
        null=True,
    )
    pre_minutes = models.DurationField(default=timedelta(minutes=0))
    last_transaction_minutes = models.DurationField(default=timedelta(minutes=0))
    remain_minutes = models.DurationField(default=timedelta(minutes=0))

    @property
    def total_minutes(self) -> int:
        from django.db.models import Sum

        spend_qs = self.dealer.talk_time_transactions.filter(
            type=TalkTimeBalanceType.BUY
        )
        agg = spend_qs.aggregate(used_us=Sum("minutes"))

        return (
            int(agg.get("used_us").total_seconds() // 60) if agg.get("used_us") else 0
        )

    @property
    def used_minutes(self) -> int:
        from django.db.models import Sum

        spend_qs = self.dealer.talk_time_transactions.filter(
            type=TalkTimeBalanceType.SPEND
        )
        agg = spend_qs.aggregate(used_us=Sum("minutes"))

        return (
            int(agg.get("used_us").total_seconds() // 60) if agg.get("used_us") else 0
        )

    @property
    def remaining_minutes(self) -> int:
        return self.total_minutes - self.used_minutes
