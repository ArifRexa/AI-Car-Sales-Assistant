from django.db import models
from django.utils import timezone


class BaseModelQuerySet(models.QuerySet):
    def delete(self, soft=True):
        if soft:
            delete_time = timezone.now()
            deleted = self.update(is_deleted=True, deleted_at=delete_time)
            return (deleted, {"deleted": deleted, "deleted_at": delete_time})
        else:
            return super().delete()

    def get_all(self, *args, **kwargs):
        return super().all()

    def all(self):
        return super().all().exclude(is_deleted=True)

    # def filter(self, *args, **kwargs):
    #     return super().filter(*args, **kwargs).exclude(is_deleted=True)


class BaseModelManager(models.Manager):
    def get_queryset(self):
        return BaseModelQuerySet(self.model, using=self._db)

    def get_all(self, *args, **kwargs):
        return self.get_queryset().get_all(args, kwargs)


class BaseModel(models.Model):
    """Base Model for all model, All model will be inherited from this base class"""

    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True, editable=False)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    # objects = BaseModelManager()

    class Meta:
        abstract = True


class AddressModelMixin(models.Model):
    """Address mixin class for addresses"""

    street_address = models.TextField(
        default="",
        blank=True,
    )
    zip_code = models.CharField(
        max_length=255,
        default="",
        blank=True,
    )
    city = models.CharField(
        max_length=255,
        default="",
        blank=True,
    )
    state = models.CharField(
        max_length=255,
        default="",
        blank=True,
    )
    country = models.CharField(
        max_length=255,
        default="",
        blank=True,
    )
    lat = models.CharField(
        max_length=32,
        blank=True,
        default="",
    )
    lng = models.CharField(
        max_length=32,
        blank=True,
        default="",
    )
    county = models.CharField(
        max_length=255,
        default="",
        blank=True,
    )

    class Meta:
        abstract = True


class VehicleModelMixin(models.Model):
    """Base mixins model for vehicle, all type of vehicle model will be inherited from this."""

    brand = models.CharField(max_length=255)
    model = models.CharField(max_length=255)
    year = models.PositiveIntegerField(null=True, blank=True)
    mileage = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )

    class Meta:
        abstract = True


class ItemModelMixin(models.Model):
    """Base mixins model for items, all type of item model will be inherited from this."""

    name = models.CharField(max_length=512)
    code = models.CharField(max_length=512, db_index=True)
    description = models.TextField(null=True, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    stock_quantity = models.PositiveIntegerField()

    class Meta:
        abstract = True
