from django.utils import timezone
import uuid
from django.dispatch import receiver
from django.db import models, transaction
from django.db.models.signals import post_save
from djstripe.models import Customer, Subscription
from rest_framework.exceptions import ValidationError
from config.mixins.models import AddressModelMixin, BaseModel
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)



class CustomUserManager(BaseUserManager):
    """Custom user manager for User model"""

    def create_user(self, email, password=None, **extra_fields):
        """
        Creates and saves a User with the given email,
        first name, last name, phone number and password.
        """
        if not email:
            raise ValueError("Users must have an email address")

        # Ensure email uniqueness manually before creating
        if self.model.objects.filter(email=email).exists():
            raise ValidationError("A User with this email already exists.")

        user = self.model(
            email=self.normalize_email(email),
            **extra_fields,
        )

        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra_fields):
        """
        Creates and saves a Super User with the given email, username,
        first name, last name, phone number and password.
        """

        if not email:
            raise ValueError("Users must have an email address")

        # Ensure email uniqueness manually before creating
        if self.model.objects.filter(email=email).exists():
            raise ValidationError("A User with this email already exists.")

        user = self.model(
            email=self.normalize_email(email),
            **extra_fields,
        )

        user.set_password(password)
        user.is_staff = True
        user.is_admin = True
        user.is_superuser = True
        user.is_verified = True
        user.user_type = "admin"
        user.save(using=self._db)
        return user

    def create_dealer(self, email, password=None, **extra_fields):
        with transaction.atomic():
            try:
                user = self.create_user(
                    email=self.normalize_email(email),
                    password=password,
                    user_type="dealer",
                    **extra_fields,
                )
                Dealer.objects.get_or_create(user=user)
                return user
            except Exception as e:
                raise ValidationError({"error": str(e)})


class User(AbstractBaseUser, PermissionsMixin, BaseModel, AddressModelMixin):
    """
    Custom user model for user authentication.
    """

    # username = models.CharField(
    #     verbose_name="username",
    #     max_length=255,
    #     unique=True,
    #     error_messages={
    #         "unique": _("A user with that username already exists."),
    #     },
    # )

    email = models.EmailField(
        verbose_name="email address",
        max_length=255,
        unique=True,
    )

    name = models.CharField(max_length=255, blank=False)
    # last_name = models.CharField(max_length=255, blank=False)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    website = models.URLField(null=True, blank=True)
    about = models.TextField(null=True, blank=True)
    profile_picture = models.ImageField(
        upload_to="profile_pictures/", null=True, blank=True
    )
    cover_photo = models.ImageField(
        upload_to="cover_photos/", null=True, blank=True
    )

    is_remembered = models.BooleanField(default=False, null=True, blank=True)

    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    is_admin = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)

    # uuid unique field
    uuid = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)

    objects = CustomUserManager()

    user_type = models.CharField(
        choices=[
            ("admin", "Admin"),
            ("dealer", "Dealer"),
            # ("user", "User"),
        ],
        default="dealer",
        db_index=True,
    )
    email_verification_resend_count = models.PositiveIntegerField(default=0, help_text="Number of email verification resend attempts")
    last_email_verification_resend = models.DateTimeField(null=True, blank=True, help_text="Timestamp of the last resend attempt")

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    def __str__(self):
        return self.email
    @property
    def dealer_details(self):
        return self.dealer  # Let it raise Dealer.DoesNotExist
    

    def can_resend_verification_email(self):
        """Check if the user can resend the verification email."""
        if self.is_verified:
            return False, "Email is already verified."
        
        max_attempts = 3
        cooldown_hours = 2

        if self.email_verification_resend_count >= max_attempts:
            if self.last_email_verification_resend:
                time_elapsed = timezone.now() - self.last_email_verification_resend
                if time_elapsed.total_seconds() < cooldown_hours * 3600:
                    remaining_time = int(cooldown_hours * 3600 - time_elapsed.total_seconds())
                    return False, f"You have reached the maximum resend attempts. Please wait {remaining_time // 60} minutes before trying again."
            else:
                # Reset count if cooldown period has passed
                self.email_verification_resend_count = 0
                self.save()
        
        return True, ""

    def increment_resend_count(self):
        """Increment the resend count and update the last resend timestamp."""
        self.email_verification_resend_count += 1
        self.last_email_verification_resend = timezone.now()
        self.save()


class TwilioVoiceChoice(models.TextChoices):
    """Twilio Voice Choice"""
    
    # ["alloy", "shimmer", "echo"

    ALLOY = "alloy", "Alloy"
    SHIMMER = "shimmer", "Shimmer"
    ECHO = "echo", "Echo"

class Dealer(BaseModel):
    """Dealer model"""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="dealer_details"
    )
    # Dealer fields
    business_name = models.CharField(max_length=510, null=True, blank=True)
    business_email = models.EmailField(null=True, blank=True)
    business_summary = models.TextField(null=True, blank=True)

    # stripe
    stripe_customer = models.OneToOneField(
        Customer,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="dealer",
    )

    # Dealer notification settings
    # Choices for notification methods.
    notification_method_choices = [
        ("send_email_notification", "Send Email Notification"),
        ("once_an_hour_at_most", "Once an hour at most"),
        ("never", "Never"),
    ]

    # Field to store the notification methods for a user.
    notification_method = models.CharField(
        max_length=25, choices=notification_method_choices, default="never"
    )

    is_send_tips_and_tricks = models.BooleanField(default=False)
    is_send_offers_and_promotions = models.BooleanField(default=False)
    is_send_research_opportunities = models.BooleanField(default=False)
    is_send_developer_newsletters = models.BooleanField(default=False)
    is_send_platform_changelogs = models.BooleanField(default=False)

    sign_in_notification_method_choices = [
        ("most_secure", "Most Secure"),
        ("standard", "Standard"),
        ("dont_send", "Don't send"),
    ]

    # Field to store the notification methods for a user.
    sign_in_notification_method = models.CharField(
        max_length=15, choices=sign_in_notification_method_choices, default="dont_send"
    )

    registration_source = models.CharField(
        max_length=10,
        choices=[("by_ai", "By AI"), ("organic", "Organic")],
        default="organic",
        help_text="Source of dealer registration (AI chatbot or organic)",
    )
    
    twilio_number = models.CharField(max_length=15, null=True, blank=True)
    voice = models.CharField(max_length=15, choices=TwilioVoiceChoice.choices, default=TwilioVoiceChoice.SHIMMER)

    def __str__(self):
        return str(self.user)

    @property
    def active_subscription(self):
        """Get the dealer's active subscription, if any"""
        if not self.stripe_customer:
            return None

        subscriptions = Subscription.objects.filter(
            customer=self.stripe_customer, status="active"
        )

        return subscriptions.first()

    @property
    def subscription_type(self):
        """Get the dealer's subscription type (basic or enterprise)"""
        subscription = self.active_subscription
        if not subscription:
            return None

        # Get the Price object from the subscription
        if not subscription.items.exists():
            return None

        subscription_item = subscription.items.first()
        price = subscription_item.price

        # Get the Product associated with the Price
        product = price.product

        # Map the product name to a subscription type
        product_name = product.name.lower()
        if "business" in product_name:
            return "business"
        elif "enterprise" in product_name:
            return "enterprise"
        return None

    @property
    def has_active_subscription(self):
        """Check if dealer has any active subscription"""
        return self.active_subscription is not None


@receiver(post_save, sender=User)
def create_dealer_profile(sender, instance, created, **kwargs):
    if created:
        if instance.user_type == "dealer":
            dealer, created = Dealer.objects.get_or_create(user=instance)

@receiver(post_save, sender=User)
def create_notification(sender, instance, created, **kwargs):
    if created:
        if instance.user_type == "dealer":
            from notification.models import Notification

            message = f"New dealer registered: {instance.name}"

            # Create Notifications.
            Notification.objects.create(
                notification_type="NEW_DEALER_REG",
                message=message,
                content_object=instance,
                is_admin_notification=True,
            )


class Customer(BaseModel):
    """This model refer to the normal user, who will use the chat applications"""

    email = models.EmailField(unique=True)
    name = models.CharField(max_length=512, null=True, blank=True)
    phone_number = models.CharField(max_length=15, null=True, blank=True)

    def __str__(self):
        return str(self.email)


class Visitor(BaseModel):
    session_key = models.CharField(max_length=40, unique=True)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()

    def __str__(self):
        return self.session_key
