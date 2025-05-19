from django.db import models
from config.mixins.models import BaseModel, AddressModelMixin
from authentication.models import User  # Import User model from authentication app
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from utils.vehicle_trade_in.emails import send_trade_in_request_booking_confirmation
from notification.models import Notification

# TODO: will be removed
# class ContactDetails(BaseModel, AddressModelMixin):
#     user = models.ForeignKey(
#         User, on_delete=models.CASCADE, related_name="contact_details"
#     )
#     session_id = models.CharField(max_length=100, unique=True)
#     phone_number = models.CharField(max_length=20)

#     def __str__(self):
#         return f"{self.user.name} - {self.session_id}"

#     class Meta:
#         verbose_name = "Contact Detail"
#         verbose_name_plural = "Contact Details"


class TradeInRequest(BaseModel):
    dealer = models.ForeignKey(
        "authentication.Dealer",
        related_name="dealer_trade_in_request",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    model_name = models.CharField(max_length=100, blank=True, null=True)
    manufacturing_date = models.CharField(max_length=10, blank=True, null=True)
    buying_date = models.CharField(max_length=10, blank=True, null=True)
    defects = models.TextField(blank=True, null=True)
    purchase_price = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True
    )
    ai_suggested_trade_in_price = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True
    )
    customer_expected_trade_in_price = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True
    )
    customer = models.ForeignKey(
        "authentication.Customer",
        related_name="customer_trade_in_request",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    selected_vehicle = models.ForeignKey(
        "inventory.VehicleDetails",
        related_name="trade_in_vehicle",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )

    def __str__(self):
        if not self.customer:
            return f"{self.id}"
        return f"{self.customer.name} - {self.model_name}"

    class Meta:
        verbose_name = "Trade-In Request"
        verbose_name_plural = "Trade-In Requests"


@receiver(post_save, sender=TradeInRequest)
def send_booking_confirmation(sender, instance, created, **kwargs):
    try:
        if created and instance.customer:
            defects = instance.defects if instance.defects else None

            send_trade_in_request_booking_confirmation(
                instance.customer,
                instance.selected_vehicle,
                instance.model_name,
                defects,
            )
    except Exception as e:
        # Log error
        print(str(e))


@receiver(post_save, sender=TradeInRequest)
def create_notification(sender, instance, created, **kwargs):
    if created:
        email = instance.customer.email if instance.customer.email else "User"
        message = f"Trade-in request booked by {email}"
        Notification.objects.create(
            notification_type="TRADE_IN",
            message=message,
            dealer=instance.dealer if instance.dealer else None,
            content_object=instance,
        )
