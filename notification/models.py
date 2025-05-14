from django.db import models
from config.mixins.models import BaseModel
from authentication.models import User, Dealer


# class AutomatedNotficationConfiguration(BaseModel):
#     """
#     This class is responsible for holds the notification automation settings for dealers.
#     """

#     dealer = models.OneToOneField(
#         Dealer, db_index=True, on_delete=models.CASCADE, null=True, blank=True
#     )

#     # Choices for notification methods.
#     notification_method_choices = [
#         ("send_email_notification", "Send Email Notification"),
#         ("once_an_hour_at_most", "Once an hour at most"),
#         ("never", "Never"),
#     ]

#     # Field to store the notification methods for a user.
#     notification_method = models.CharField(
#         max_length=25, choices=notification_method_choices, default="never"
#     )

#     is_send_tips_and_tricks = models.BooleanField(default=False)
#     is_send_offers_and_promotions = models.BooleanField(default=False)
#     is_send_research_opportunities = models.BooleanField(default=False)
#     is_send_developer_newsletters = models.BooleanField(default=False)
#     is_send_platform_changelogs = models.BooleanField(default=False)

#     sign_in_notification_method_choices = [
#         ("most_secure", "Most Secure"),
#         ("standard", "Standard"),
#         ("dont_send", "Don't send"),
#     ]

#     # Field to store the notification methods for a user.
#     sign_in_notification_method = models.CharField(
#         max_length=15, choices=sign_in_notification_method_choices, default="never"
#     )

#     class Meta:
#         verbose_name = "Notification Configuration"
#         verbose_name_plural = "Notification Configurations"

#     def __str__(self):
#         return f"{self.user} - {self.is_automated_notification_enabled}"
