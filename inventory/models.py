from django.db import models
from config.mixins.models import BaseModel, VehicleModelMixin, ItemModelMixin


class VehicleDetails(BaseModel, VehicleModelMixin):
    """Car Details model, car details will store under the delears."""

    dealer = models.ForeignKey(
        "authentication.Dealer",
        related_name="dealer_vehicles",
        on_delete=models.CASCADE,
    )
    # Vehicle identification number
    vin = models.CharField(max_length=512, unique=True, db_index=True)

    stock_no = models.CharField(max_length=512, null=True, blank=True)
    plate_no = models.CharField(max_length=512, null=True, blank=True)

    body_style = models.CharField(max_length=512, null=True, blank=True)
    engine_type = models.CharField(max_length=512, null=True, blank=True)
    fuel_type = models.CharField(max_length=512, null=True, blank=True)
    odometer = models.CharField(max_length=512, null=True, blank=True)
    color = models.CharField(max_length=512, null=True, blank=True)
    consign = models.CharField(max_length=512, null=True, blank=True)

    date_in = models.DateField(null=True, blank=True)
    date_out = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.brand} - {self.model}"

    class Meta:
        verbose_name = "Vehicle Details"
        verbose_name_plural = "Vehicle Details"


class VehicleItemInventory(ItemModelMixin, BaseModel):
    """Vehicle Item Inventory Stock Details"""

    dealer = models.ForeignKey(
        "authentication.Dealer", related_name="dealer_items", on_delete=models.CASCADE
    )

    class Meta:
        verbose_name = "Vehicle Item Inventory"
        verbose_name_plural = "Vehicle Item Inventories"

    def __str__(self):
        return f"{self.name} - {self.price} - {self.stock_quantity}"

    def increase_stock(self, quantity):
        """Increase stock"""
        self.stock_quantity += quantity
        self.save()

    def reduce_stock(self, quantity):
        """Reduce stock when an order is placed."""
        if self.stock_quantity >= quantity:
            self.stock_quantity -= quantity
            self.save()
        else:
            raise ValueError("Insufficient stock quantity!")
