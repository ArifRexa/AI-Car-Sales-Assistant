from . import consumers
from django.db import models
from django.db.models import F
from django.dispatch import receiver
from config.mixins.models import BaseModel
from authentication.models import User, Dealer
from django.db.models.signals import post_save
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey


def generate_notification_message(notification_type, content_object):
    """
    Generate messages for diffrent types of notifications.

    params:
    notification_type: the type of notification,
    content_object: the object that triggered the notification like: test drive, trade-in, new registration etc.

    """

    if notification_type == "SUBSCRIPTION":
        # Pass the dealer objects to content_object
        return f"New subscription purchased by {content_object.user.name}"
    elif notification_type == "NEW_DEALER_REG":
        # Pass the dealer objects to content_object
        return f"New dealer registered: {content_object.dealer.user.name}"
    elif notification_type == "SUPPORT_TICKET":
        return f"New support ticket created by {content_object.dealer.user.name}"
    elif notification_type == "TEST_DRIVE":
        return f"Test drive booked by {content_object.customer.email}"
    elif notification_type == "TECHNICAL_ASSISTANCE":
        return f"Technical assistance appointment booked by {content_object.customer.email}"
    elif notification_type == "TRADE_IN":
        return f"Trade-in request booked by {content_object.customer.email}"
    elif notification_type == "TALK_TO_HUMAN":
        return f"Talk-to-human appointment booked by {content_object.customer.email}"

    return "New notification"


class NotificationCount(BaseModel):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        db_index=True,
        related_name="notifications_count",
    )
    total_count = models.PositiveBigIntegerField(default=0)

    def __str__(self):
        return f"{self.user} - {self.total_count}"


class Notification(BaseModel):
    NOTIFICATION_TYPES = (
        # Admin and Dealer
        ("SUBSCRIPTION", "Subscription"),
        ("NEW_DEALER_REG", "New Dealer Registration"),
        ("SUPPORT_TICKET", "Support Ticket"),
        # User and Dealer
        ("TEST_DRIVE", "Test Drive"),
        ("TECHNICAL_ASSISTANCE", "Technical Assistance"),
        ("TRADE_IN", "Trade-In"),
        ("TALK_TO_HUMAN", "Talk to Human"),
    )

    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES)
    message = models.TextField()

    # Dealer for sendings dealers notifications.
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, null=True, blank=True)

    # Relation with diffrent models dynamically for diffrent types of notifications based on the context.
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True)
    object_id = models.PositiveIntegerField(null=True)
    content_object = GenericForeignKey("content_type", "object_id")

    is_read = models.BooleanField(default=False, db_index=True)
    is_admin_notification = models.BooleanField(default=False, db_index=True)

    def __str__(self):
        return f"{self.notification_type} for {self.dealer}"


@receiver(post_save, sender=Notification)
def send_notification(sender, instance, created, **kwargs):
    if created:
        try:
            # Handle notification count.
            if instance.dealer and not instance.is_admin_notification:
                notification_count_obj, created = (
                    NotificationCount.objects.get_or_create(user=instance.dealer.user)
                )
                notification_count_obj.total_count += 1
                notification_count_obj.save()

            if instance.is_admin_notification:
                admin_users = User.objects.filter(is_admin=True)

                existing_counts = NotificationCount.objects.filter(user__in=admin_users)

                existing_counts.update(total_count=F("total_count") + 1)

                existing_user_ids = existing_counts.values_list("user_id", flat=True)
                missing_admins = admin_users.exclude(id__in=existing_user_ids)

                NotificationCount.objects.bulk_create(
                    [
                        NotificationCount(user=admin, total_count=1)
                        for admin in missing_admins
                    ]
                )

            # Send notification to socket
            consumers.send_websocket_notification(instance)

        except Exception as e:
            # Log error
            print(str(e))
