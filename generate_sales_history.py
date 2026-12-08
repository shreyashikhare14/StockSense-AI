
import pandas as pd
import numpy as np
from pathlib import Path

# Reproducible sample data
np.random.seed(42)

# Read existing inventory products
BASE_DIR = Path(__file__).resolve().parent
inventory_file = BASE_DIR / "data" / "sample_inventory.csv"

inventory = pd.read_csv(inventory_file)

# Generate 180 days of historical sales
dates = pd.date_range(
    end=pd.Timestamp.today().normalize() - pd.Timedelta(days=1),
    periods=180,
    freq="D"
)

records = []

for _, product in inventory.iterrows():

    product_name = product["product"]
    base_sales = float(product["daily_sales"])

    for date in dates:

        # Weekly demand variation
        weekday_factor = 1.2 if date.weekday() in [5, 6] else 1.0

        # Small monthly seasonal variation
        seasonal_factor = 1 + 0.15 * np.sin(
            2 * np.pi * date.day_of_year / 365
        )

        # Random demand variation
        noise = np.random.normal(1, 0.15)

        predicted_sales = (
            base_sales *
            weekday_factor *
            seasonal_factor *
            noise
        )

        units_sold = max(0, round(predicted_sales))

        records.append({
            "product": product_name,
            "date": date.date(),
            "units_sold": units_sold
        })

# Create DataFrame
sales_df = pd.DataFrame(records)

# Save dataset
output_file = BASE_DIR / "data" / "historical_sales.csv"
sales_df.to_csv(output_file, index=False)

print("Historical sales dataset created successfully!")
print("Total records:", len(sales_df))
print("Products:", sales_df["product"].nunique())
print("Date range:", sales_df["date"].min(), "to", sales_df["date"].max())
print("Saved at:", output_file)
print("\nSample records:")
print(sales_df.head(10))
