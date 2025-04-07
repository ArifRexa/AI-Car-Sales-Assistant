from django.db import models

# Create your models here.

class ContactDetails(models.Model):
    session_id = models.CharField(max_length=100, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone_number = models.CharField(max_length=20)
    street_address = models.CharField(max_length=200)
    zip_code = models.CharField(max_length=10)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.session_id}"

    class Meta:
        verbose_name = "Contact Detail"
        verbose_name_plural = "Contact Details"


class TradeInRequest(models.Model):
    # User Contact Details
    session_id = models.CharField(max_length=100, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone_number = models.CharField(max_length=20)
    street_address = models.CharField(max_length=200)
    zip_code = models.CharField(max_length=10)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    dealership_name = models.CharField(max_length=200, blank=True, null=True)
    dealership_address = models.CharField(max_length=200, blank=True, null=True)
    model_name = models.CharField(max_length=100, blank=True, null=True)
    manufacturing_date = models.CharField(max_length=10, blank=True, null=True)
    buying_date = models.CharField(max_length=10, blank=True, null=True)
    defects = models.TextField(blank=True, null=True)
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    suggested_trade_in_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)  # New field
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.model_name} - {self.session_id}"

    class Meta:
        verbose_name = "Trade-In Request"
        verbose_name_plural = "Trade-In Requests"