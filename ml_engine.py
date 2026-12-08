
import joblib
import pandas as pd
import numpy as np

from pathlib import Path


# --------------------------------------------------
# 1. FILE PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "data" / "demand_model.pkl"

HISTORY_PATH = BASE_DIR / "data" / "historical_sales.csv"

_model = None


# --------------------------------------------------
# 2. LOAD TRAINED MODEL
# --------------------------------------------------

def load_model():

    global _model

    if _model is None:

        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"ML model not found: {MODEL_PATH}"
            )

        _model = joblib.load(
            MODEL_PATH
        )

    return _model


# --------------------------------------------------
# 3. LOAD HISTORICAL SALES
# --------------------------------------------------

def load_history():

    if not HISTORY_PATH.exists():
        raise FileNotFoundError(
            f"Historical data not found: {HISTORY_PATH}"
        )

    df = pd.read_csv(
        HISTORY_PATH
    )

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce"
    )

    df["units_sold"] = pd.to_numeric(
        df["units_sold"],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            "product",
            "date",
            "units_sold"
        ]
    )

    return df.sort_values(
        ["product", "date"]
    )


# --------------------------------------------------
# 4. PREDICT PRODUCT DEMAND
# --------------------------------------------------

def predict_product_demand(
    product,
    days=30
):

    if not isinstance(days, int) or not 1 <= days <= 90:
        raise ValueError(
            "Prediction days must be an integer between 1 and 90."
        )

    model = load_model()

    history = load_history()

    product_history = history[
        history["product"].astype(str) == str(product)
    ].sort_values(
        "date"
    ).copy()

    if len(product_history) < 8:
        raise ValueError(
            f"Not enough historical sales for {product}."
        )

    sales_history = (
        product_history["units_sold"]
        .astype(float)
        .tolist()
    )

    last_date = product_history["date"].max()

    if last_date.normalize() < pd.Timestamp.today().normalize() - pd.Timedelta(days=1):
        raise ValueError(
            "Historical sales are outdated. Update sales data before forecasting."
        )

    results = []

    # --------------------------------------------------
    # 5. GENERATE FUTURE PREDICTIONS
    # --------------------------------------------------

    for i in range(1, days + 1):

        future_date = (
            last_date +
            pd.Timedelta(days=i)
        )

        # Lag features
        lag_1 = sales_history[-1]

        lag_7 = sales_history[-7]

        rolling_7 = np.mean(
            sales_history[-7:]
        )

        # Input features must match training features
        input_data = pd.DataFrame([{

            "product": str(product),

            "day_of_week": future_date.day_of_week,

            "day_of_year": future_date.day_of_year,

            "month": future_date.month,

            "lag_1": lag_1,

            "lag_7": lag_7,

            "rolling_7": rolling_7

        }])

        prediction = float(
            model.predict(input_data)[0]
        )

        prediction = max(
            0,
            prediction
        )

        results.append({

            "date": future_date,

            "predicted_sales": round(
                prediction,
                2
            )

        })

        # Recursive prediction:
        # Predicted sales become input for the next day.

        sales_history.append(
            prediction
        )

    # --------------------------------------------------
    # 6. CREATE FORECAST RESULT
    # --------------------------------------------------

    result_df = pd.DataFrame(
        results
    )

    total_demand = result_df[
        "predicted_sales"
    ].sum()

    average_demand = (
        total_demand / days
    )

    return {

        "product": product,

        "forecast_days": days,

        "daily_predictions": result_df,

        "total_predicted_demand": round(
            float(total_demand),
            2
        ),

        "average_daily_demand": round(
            float(average_demand),
            2
        )

    }
