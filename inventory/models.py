from django.db import models
class InventoryItem(models.Model):
    product = models.CharField(max_length=160)
    category = models.CharField(max_length=100, blank=True)
    current_stock = models.PositiveIntegerField(default=0)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    daily_sales = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    expiry_date = models.DateField(null=True, blank=True)
    supplier_lead_days = models.PositiveIntegerField(default=7)
    uploaded_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return self.product
    class Meta:
        ordering = ["product"]
