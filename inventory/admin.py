from django.contrib import admin
from .models import InventoryItem
@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ("product","category","current_stock","daily_sales","expiry_date","supplier_lead_days")
    search_fields = ("product","category")
    list_filter = ("category",)
