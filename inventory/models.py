from django.db import models
from config.mixins.models import BaseModel, VehicleModelMixin, ItemModelMixin


class DealerVehicleInventoryFile(BaseModel):
    dealer = models.ForeignKey(
        "authentication.Dealer",
        related_name="dealer_vehicle_inventory_files",
        on_delete=models.CASCADE,
    )
    file = models.FileField(upload_to="dealer/vehicle_inventory_files")
    is_extracted_to_db = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.dealer} - {self.file.name}"


class VehicleDetails(BaseModel, VehicleModelMixin):
    """Car Details model, car details will store under the delears."""

    dealer = models.ForeignKey(
        "authentication.Dealer",
        related_name="dealer_vehicles",
        on_delete=models.CASCADE,
    )
    # Vehicle identification number
    vin = models.CharField(max_length=512, db_index=True)
    series = models.CharField(max_length=512, null=True, blank=True)
    trim = models.CharField(max_length=512, null=True, blank=True)
    odometer = models.CharField(max_length=512, null=True, blank=True)
    odometer_unit = models.CharField(max_length=32, choices=[("km", "KM")], default="km")
    exterior_color = models.CharField(max_length=512, null=True, blank=True)
    interior_color = models.CharField(max_length=512, null=True, blank=True)
    options = models.TextField(null=True, blank=True)


    # stock_id = models.CharField(max_length=512, null=True, blank=True)
    # plate_no = models.CharField(max_length=512, null=True, blank=True)

    # body_style = models.CharField(max_length=512, null=True, blank=True)
    # engine_type = models.CharField(max_length=512, null=True, blank=True)
    # fuel_type = models.CharField(max_length=512, null=True, blank=True)
    
    # color = models.CharField(max_length=512, null=True, blank=True)
    # consign = models.CharField(max_length=512, null=True, blank=True)

    # date_in = models.DateField(null=True, blank=True)
    # date_out = models.DateField(null=True, blank=True)

    # price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.brand} - {self.model}"

    class Meta:
        verbose_name = "Vehicle Details"
        verbose_name_plural = "Vehicle Details"
        unique_together = ("dealer", "vin")


class VehicleItemInventory(ItemModelMixin, BaseModel):
    """Vehicle Item Inventory Stock Details"""

    dealer = models.ForeignKey(
        "authentication.Dealer", related_name="dealer_items", on_delete=models.CASCADE
    )

    class Meta:
        verbose_name = "Vehicle Item Inventory"
        verbose_name_plural = "Vehicle Item Inventories"
        unique_together = ("dealer", "code")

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
