from django.db import models
import uuid
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from config.mixins.models import BaseModel, AddressModelMixin
from django.utils.translation import gettext_lazy as _
from django.db import transaction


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
            raise ValueError("A user with this email already exists.")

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

        user = self.create_user(
            email=self.normalize_email(email),
            password=password,
            **extra_fields,
        )

        user.is_staff = True
        user.is_admin = True
        user.is_superuser = True
        user.save(using=self._db)
        return user

    def create_dealer(self, email, password, **extra_fields):
        with transaction.atomic():
            try:
                user = self.create_user(
                    email=self.normalize_email(email),
                    password=password,
                    **extra_fields,
                )

                Dealer.objects.create(user=user)
                return user
            except Exception as e:
                print(f"Error creating dealer: {e}")
                return None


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
            ("user", "User"),
        ],
        default="user",
        db_index=True,
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    def __str__(self):
        return self.email


class Dealer(BaseModel):
    """Dealer model"""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="dealer_details"
    )

    # dealer specific information

    def __str__(self):
        return str(self.user)
