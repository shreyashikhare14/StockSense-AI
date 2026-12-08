from django.db import migrations, models
class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="InventoryItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("product", models.CharField(max_length=160)),
                ("category", models.CharField(blank=True, max_length=100)),
                ("current_stock", models.PositiveIntegerField(default=0)),
                ("unit_cost", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("selling_price", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("daily_sales", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("expiry_date", models.DateField(blank=True, null=True)),
                ("supplier_lead_days", models.PositiveIntegerField(default=7)),
                ("uploaded_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering":["product"]},
        ),
    ]
