
from inventory.ml_engine import predict_product_demand

result = predict_product_demand(
    product="Fresh Milk",
    days=30
)

print("\n===== STOCKSENSE AI ML FORECAST =====")

print("Product:", result["product"])

print(
    "Forecast Days:",
    result["forecast_days"]
)

print(
    "Total Predicted Demand:",
    result["total_predicted_demand"],
    "units"
)

print(
    "Average Daily Demand:",
    result["average_daily_demand"],
    "units"
)

print("\nDaily Predictions:")

print(
    result["daily_predictions"].to_string(index=False)
)

print("=====================================")
