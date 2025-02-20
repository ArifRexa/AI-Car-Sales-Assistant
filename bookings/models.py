from django.db import models
from config.mixins.models import BaseModel


class VehicleBooking(BaseModel):
    """Vehicle Booking Model for test drives, or others."""

    user = models.ForeignKey(
        "authentication.User",
        related_name="user_vehicle_bookings",
        on_delete=models.CASCADE,
    )
    vehicle = models.ForeignKey(
        "inventory.VehicleDetails",
        related_name="vehicle_bookings",
        on_delete=models.CASCADE,
    )
    booked_time = models.DateTimeField(db_index=True)
    booking_status_choices = [
        # ("pending", "Pending"),
        ("approved", "Approved"),
        ("failed", "Failed"),
        ("completed", "Completed"),
    ]
    booking_status = models.CharField(
        max_length=12, choices=booking_status_choices, default="approved", db_index=True
    )

    class Meta:
        verbose_name_plural = "Vehicle Bookings"
        verbose_name = "Vehicle Booking"

    def __str__(self):
        return f"{self.user.email} booked car, brand: {self.vehicle.brand}, model: {self.vehicle.model}"
